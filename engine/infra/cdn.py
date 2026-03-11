"""Boss 51: FILE CDN."""
import hashlib, time
from dataclasses import dataclass, field
from typing import Dict, Optional, List

@dataclass
class CDNFile:
    file_id: str
    content_hash: str
    size: int
    mime_type: str = "application/octet-stream"
    encrypted: bool = True
    uploaded: float = field(default_factory=time.time)
    download_count: int = 0

class CDN:
    def __init__(self, max_file_size: int = 2 * 1024**3):
        self.max_file_size = max_file_size
        self._files: Dict[str, CDNFile] = {}
        self._by_hash: Dict[str, str] = {}

    def upload(self, data: bytes, mime_type: str = "application/octet-stream", encrypted: bool = True) -> CDNFile:
        if len(data) > self.max_file_size:
            raise ValueError("File too large")
        h = hashlib.sha256(data).hexdigest()
        if h in self._by_hash:
            return self._files[self._by_hash[h]]  # dedup
        fid = h[:16]
        f = CDNFile(file_id=fid, content_hash=h, size=len(data),
                    mime_type=mime_type, encrypted=encrypted)
        self._files[fid] = f
        self._by_hash[h] = fid
        return f

    def download(self, file_id: str) -> Optional[CDNFile]:
        f = self._files.get(file_id)
        if f:
            f.download_count += 1
        return f

    @property
    def file_count(self) -> int:
        return len(self._files)

    @property
    def total_size(self) -> int:
        return sum(f.size for f in self._files.values())
