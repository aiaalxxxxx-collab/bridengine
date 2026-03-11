"""
BridEngine Feature #25 — Mesh File Torrent
Distribute large files as chunks across mesh nodes, torrent-style.
"""
import os, hashlib, time, math
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set
from enum import Enum

class TorrentState(Enum):
    SEEDING = "seeding"
    DOWNLOADING = "downloading"
    COMPLETE = "complete"
    PAUSED = "paused"

@dataclass
class FileChunk:
    index: int
    data: bytes
    chunk_hash: str = ""

    def __post_init__(self):
        if not self.chunk_hash:
            self.chunk_hash = hashlib.sha256(self.data).hexdigest()[:16]

    @property
    def size(self) -> int:
        return len(self.data)

@dataclass
class TorrentMeta:
    file_hash: str
    file_name: str
    file_size: int
    chunk_size: int
    total_chunks: int
    chunk_hashes: List[str]
    created: float = field(default_factory=time.time)

class MeshTorrent:
    DEFAULT_CHUNK_SIZE = 4096

    def __init__(self, my_id: bytes):
        self._my_id = my_id
        self._torrents: Dict[str, TorrentMeta] = {}
        self._chunks: Dict[str, Dict[int, FileChunk]] = {}
        self._states: Dict[str, TorrentState] = {}
        self._peers: Dict[str, Set[bytes]] = {}
        self._uploaded = 0
        self._downloaded = 0

    @property
    def torrent_count(self) -> int:
        return len(self._torrents)

    @property
    def uploaded_bytes(self) -> int:
        return self._uploaded

    @property
    def downloaded_bytes(self) -> int:
        return self._downloaded

    def create_torrent(self, file_name: str, data: bytes,
                       chunk_size: int = DEFAULT_CHUNK_SIZE) -> TorrentMeta:
        total_chunks = math.ceil(len(data) / chunk_size)
        chunks = {}
        hashes = []
        for i in range(total_chunks):
            start = i * chunk_size
            chunk_data = data[start:start + chunk_size]
            chunk = FileChunk(index=i, data=chunk_data)
            chunks[i] = chunk
            hashes.append(chunk.chunk_hash)
        file_hash = hashlib.sha256(data).hexdigest()[:24]
        meta = TorrentMeta(
            file_hash=file_hash, file_name=file_name,
            file_size=len(data), chunk_size=chunk_size,
            total_chunks=total_chunks, chunk_hashes=hashes,
        )
        self._torrents[file_hash] = meta
        self._chunks[file_hash] = chunks
        self._states[file_hash] = TorrentState.SEEDING
        self._peers[file_hash] = {self._my_id}
        return meta

    def start_download(self, meta: TorrentMeta) -> bool:
        if meta.file_hash in self._torrents:
            return False
        self._torrents[meta.file_hash] = meta
        self._chunks[meta.file_hash] = {}
        self._states[meta.file_hash] = TorrentState.DOWNLOADING
        self._peers[meta.file_hash] = set()
        return True

    def add_chunk(self, file_hash: str, chunk: FileChunk) -> bool:
        meta = self._torrents.get(file_hash)
        if not meta:
            return False
        if chunk.index >= meta.total_chunks:
            return False
        expected = meta.chunk_hashes[chunk.index]
        if chunk.chunk_hash != expected:
            return False
        self._chunks[file_hash][chunk.index] = chunk
        self._downloaded += chunk.size
        if len(self._chunks[file_hash]) == meta.total_chunks:
            self._states[file_hash] = TorrentState.COMPLETE
        return True

    def get_chunk(self, file_hash: str, index: int) -> Optional[FileChunk]:
        chunks = self._chunks.get(file_hash, {})
        chunk = chunks.get(index)
        if chunk:
            self._uploaded += chunk.size
        return chunk

    def get_missing(self, file_hash: str) -> List[int]:
        meta = self._torrents.get(file_hash)
        if not meta:
            return []
        have = set(self._chunks.get(file_hash, {}).keys())
        return [i for i in range(meta.total_chunks) if i not in have]

    def progress(self, file_hash: str) -> float:
        meta = self._torrents.get(file_hash)
        if not meta:
            return 0.0
        have = len(self._chunks.get(file_hash, {}))
        return have / meta.total_chunks

    def is_complete(self, file_hash: str) -> bool:
        return self._states.get(file_hash) == TorrentState.COMPLETE

    def assemble(self, file_hash: str) -> Optional[bytes]:
        meta = self._torrents.get(file_hash)
        if not meta or not self.is_complete(file_hash):
            return None
        chunks = self._chunks[file_hash]
        data = b''
        for i in range(meta.total_chunks):
            data += chunks[i].data
        return data[:meta.file_size]

    def add_peer(self, file_hash: str, peer_id: bytes):
        if file_hash in self._peers:
            self._peers[file_hash].add(peer_id)

    def get_peers(self, file_hash: str) -> Set[bytes]:
        return self._peers.get(file_hash, set())

    def pause(self, file_hash: str):
        if file_hash in self._states:
            self._states[file_hash] = TorrentState.PAUSED

    def resume(self, file_hash: str):
        if file_hash in self._states and self._states[file_hash] == TorrentState.PAUSED:
            self._states[file_hash] = TorrentState.DOWNLOADING

    def get_state(self, file_hash: str) -> Optional[TorrentState]:
        return self._states.get(file_hash)

    def remove_torrent(self, file_hash: str) -> bool:
        if file_hash in self._torrents:
            del self._torrents[file_hash]
            self._chunks.pop(file_hash, None)
            self._states.pop(file_hash, None)
            self._peers.pop(file_hash, None)
            return True
        return False
