"""BOSS 24: FILE ENGINE — Chunked Transfer + Resume + Dedup + Encryption at Rest.

500MB file: pause/resume OK. AES-256-GCM encryption at rest.
Content-addressable deduplication by SHA-256.
"""
import os, hashlib, json, time, logging, threading
from typing import Dict, List, Optional, Tuple, Callable
from pathlib import Path
from struct import pack, unpack
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
log = logging.getLogger("data.files")

CHUNK_SIZE = 256 * 1024  # 256KB
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB


class FileMetadata:
    """Metadata for a file transfer."""
    __slots__ = ("file_id", "filename", "size", "chunk_size", "chunk_count",
                 "sha256", "mime_type", "encrypted", "created_at", "chunks_done")

    def __init__(self, file_id: str, filename: str, size: int,
                 sha256_hash: str = "", mime_type: str = "application/octet-stream"):
        self.file_id = file_id
        self.filename = filename
        self.size = size
        self.chunk_size = CHUNK_SIZE
        self.chunk_count = (size + CHUNK_SIZE - 1) // CHUNK_SIZE if size > 0 else 0
        self.sha256 = sha256_hash
        self.mime_type = mime_type
        self.encrypted = False
        self.created_at = time.time()
        self.chunks_done: set = set()

    @property
    def progress(self) -> float:
        return len(self.chunks_done) / self.chunk_count if self.chunk_count > 0 else 1.0

    @property
    def is_complete(self) -> bool:
        return len(self.chunks_done) >= self.chunk_count

    def to_dict(self) -> dict:
        return {
            "file_id": self.file_id, "filename": self.filename,
            "size": self.size, "chunk_size": self.chunk_size,
            "chunk_count": self.chunk_count, "sha256": self.sha256,
            "mime_type": self.mime_type, "encrypted": self.encrypted,
            "created_at": self.created_at,
            "chunks_done": sorted(self.chunks_done),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "FileMetadata":
        m = cls(d["file_id"], d["filename"], d["size"],
                d.get("sha256", ""), d.get("mime_type", ""))
        m.chunk_size = d.get("chunk_size", CHUNK_SIZE)
        m.chunk_count = d.get("chunk_count", 0)
        m.encrypted = d.get("encrypted", False)
        m.created_at = d.get("created_at", 0)
        m.chunks_done = set(d.get("chunks_done", []))
        return m


class ChunkedTransfer:
    """Split file into chunks, reassemble with resume."""

    @staticmethod
    def split(data: bytes, chunk_size: int = CHUNK_SIZE) -> List[Tuple[int, bytes]]:
        return [(i // chunk_size, data[i:i + chunk_size])
                for i in range(0, len(data), chunk_size)]

    @staticmethod
    def split_file(path: str, chunk_size: int = CHUNK_SIZE):
        """Generator: yields (index, chunk_bytes)."""
        idx = 0
        with open(path, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk: break
                yield idx, chunk
                idx += 1

    @staticmethod
    def assemble(chunks: Dict[int, bytes], total_chunks: int) -> bytes:
        if len(chunks) < total_chunks:
            raise ValueError(f"Missing chunks: {len(chunks)}/{total_chunks}")
        return b"".join(chunks[i] for i in range(total_chunks))

    @staticmethod
    def hash_file(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                block = f.read(65536)
                if not block: break
                h.update(block)
        return h.hexdigest()

    @staticmethod
    def hash_bytes(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()


class FileEncryption:
    """AES-256-GCM file encryption at rest."""

    @staticmethod
    def generate_key() -> bytes:
        return os.urandom(32)

    @staticmethod
    def encrypt_chunk(key: bytes, chunk: bytes, chunk_idx: int) -> bytes:
        nonce = pack(">I", chunk_idx).rjust(12, b"\x00")
        return AESGCM(key).encrypt(nonce, chunk, pack(">I", chunk_idx))

    @staticmethod
    def decrypt_chunk(key: bytes, enc_chunk: bytes, chunk_idx: int) -> bytes:
        nonce = pack(">I", chunk_idx).rjust(12, b"\x00")
        return AESGCM(key).decrypt(nonce, enc_chunk, pack(">I", chunk_idx))

    @staticmethod
    def encrypt_file(key: bytes, data: bytes) -> bytes:
        nonce = os.urandom(12)
        return nonce + AESGCM(key).encrypt(nonce, data, None)

    @staticmethod
    def decrypt_file(key: bytes, enc_data: bytes) -> bytes:
        return AESGCM(key).decrypt(enc_data[:12], enc_data[12:], None)


class DedupStore:
    """Content-addressable dedup by SHA-256. Same file → same blob."""
    def __init__(self, store_dir: str = ".files"):
        self._dir = Path(store_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._refs: Dict[str, int] = {}

    def _blob_path(self, h: str) -> Path:
        return self._dir / h[:2] / h

    def store(self, data: bytes) -> str:
        h = hashlib.sha256(data).hexdigest()
        bp = self._blob_path(h)
        if not bp.exists():
            bp.parent.mkdir(parents=True, exist_ok=True)
            bp.write_bytes(data)
        self._refs[h] = self._refs.get(h, 0) + 1
        return h

    def retrieve(self, h: str) -> Optional[bytes]:
        bp = self._blob_path(h)
        return bp.read_bytes() if bp.exists() else None

    def exists(self, h: str) -> bool:
        return self._blob_path(h).exists()

    def deref(self, h: str):
        if h in self._refs:
            self._refs[h] -= 1
            if self._refs[h] <= 0:
                bp = self._blob_path(h)
                if bp.exists(): bp.unlink()
                del self._refs[h]

    @property
    def blob_count(self) -> int: return len(self._refs)

    @property
    def total_size(self) -> int:
        total = 0
        for h in self._refs:
            bp = self._blob_path(h)
            if bp.exists(): total += bp.stat().st_size
        return total


class DownloadManager:
    """Download manager: pause/resume/cancel for BridBrowser."""
    def __init__(self, download_dir: str = "downloads"):
        self._dir = Path(download_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._active: Dict[str, FileMetadata] = {}
        self._chunks: Dict[str, Dict[int, bytes]] = {}
        self._lock = threading.Lock()
        self._callbacks: Dict[str, Callable] = {}

    def start(self, file_id: str, filename: str, size: int,
              on_progress: Optional[Callable] = None) -> FileMetadata:
        meta = FileMetadata(file_id, filename, size)
        with self._lock:
            self._active[file_id] = meta
            self._chunks[file_id] = {}
            if on_progress:
                self._callbacks[file_id] = on_progress
        log.info(f"Download: {filename} ({size:,}B, {meta.chunk_count} chunks)")
        return meta

    def receive_chunk(self, file_id: str, chunk_idx: int, data: bytes) -> float:
        with self._lock:
            meta = self._active.get(file_id)
            if not meta:
                raise ValueError(f"Unknown download: {file_id}")
            self._chunks[file_id][chunk_idx] = data
            meta.chunks_done.add(chunk_idx)
            progress = meta.progress
        cb = self._callbacks.get(file_id)
        if cb:
            cb(file_id, chunk_idx, progress)
        if meta.is_complete:
            self._finalize(file_id)
        return progress

    def _finalize(self, file_id: str):
        meta = self._active[file_id]
        chunks = self._chunks[file_id]
        data = ChunkedTransfer.assemble(chunks, meta.chunk_count)
        meta.sha256 = ChunkedTransfer.hash_bytes(data)
        out_path = self._dir / meta.filename
        out_path.write_bytes(data)
        log.info(f"Complete: {meta.filename} ({len(data):,}B)")

    def pause(self, file_id: str):
        meta = self._active.get(file_id)
        if meta:
            log.info(f"Paused: {meta.filename} ({meta.progress:.0%})")

    def resume(self, file_id: str) -> List[int]:
        meta = self._active.get(file_id)
        if not meta: return []
        needed = [i for i in range(meta.chunk_count) if i not in meta.chunks_done]
        log.info(f"Resume: {meta.filename}, {len(needed)} chunks left")
        return needed

    def cancel(self, file_id: str):
        with self._lock:
            self._active.pop(file_id, None)
            self._chunks.pop(file_id, None)
            self._callbacks.pop(file_id, None)

    def get_status(self, file_id: str) -> Optional[Dict]:
        meta = self._active.get(file_id)
        if not meta: return None
        return {
            "file_id": file_id, "filename": meta.filename, "size": meta.size,
            "progress": meta.progress, "complete": meta.is_complete,
            "chunks_done": len(meta.chunks_done), "chunks_total": meta.chunk_count
        }

    @property
    def active_downloads(self) -> List[str]:
        return list(self._active.keys())


class FileEngine:
    """Unified: chunked transfer + encryption at rest + dedup + downloads."""
    def __init__(self, data_dir: str = "."):
        self.data_dir = Path(data_dir)
        self.dedup = DedupStore(str(self.data_dir / ".files"))
        self.downloads = DownloadManager(str(self.data_dir / "downloads"))
        self.encryption = FileEncryption()

    def store_file(self, data: bytes,
                   encrypt_key: Optional[bytes] = None) -> Tuple[str, Optional[bytes]]:
        if encrypt_key:
            data = FileEncryption.encrypt_file(encrypt_key, data)
        h = self.dedup.store(data)
        return h, encrypt_key

    def retrieve_file(self, h: str,
                      decrypt_key: Optional[bytes] = None) -> Optional[bytes]:
        data = self.dedup.retrieve(h)
        if data and decrypt_key:
            data = FileEncryption.decrypt_file(decrypt_key, data)
        return data

    def delete_file(self, h: str):
        self.dedup.deref(h)

    @property
    def stats(self) -> Dict:
        return {
            "blobs": self.dedup.blob_count,
            "total_size_mb": round(self.dedup.total_size / 1048576, 2),
            "active_downloads": len(self.downloads.active_downloads)
        }
