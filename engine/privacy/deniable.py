"""
BridEngine Feature #8 — Plausible Deniability Storage
VeraCrypt-style: real password → real files, decoy password → fake files.
"""
import os, hashlib, hmac, struct, time, secrets
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Tuple

@dataclass
class DeniableFile:
    name: str
    data: bytes
    created: float = field(default_factory=time.time)
    modified: float = field(default_factory=time.time)

class DeniableVolume:
    MAGIC = b'BRDV'
    VERSION = 1
    HEADER_SIZE = 64
    SALT_SIZE = 32

    def __init__(self, size: int = 1024 * 1024):
        self._size = size
        self._real_files: Dict[str, DeniableFile] = {}
        self._decoy_files: Dict[str, DeniableFile] = {}
        self._real_key: Optional[bytes] = None
        self._decoy_key: Optional[bytes] = None
        self._real_salt = os.urandom(self.SALT_SIZE)
        self._decoy_salt = os.urandom(self.SALT_SIZE)
        self._locked = True
        self._active_layer: Optional[str] = None
        self._created = time.time()

    def _derive(self, password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)

    def initialize(self, real_password: str, decoy_password: str) -> bool:
        if real_password == decoy_password:
            return False
        self._real_key = self._derive(real_password, self._real_salt)
        self._decoy_key = self._derive(decoy_password, self._decoy_salt)
        self._locked = False
        self._active_layer = None
        return True

    def unlock(self, password: str) -> str:
        k1 = self._derive(password, self._real_salt)
        if hmac.compare_digest(k1, self._real_key):
            self._locked = False
            self._active_layer = 'real'
            return 'real'
        k2 = self._derive(password, self._decoy_salt)
        if hmac.compare_digest(k2, self._decoy_key):
            self._locked = False
            self._active_layer = 'decoy'
            return 'decoy'
        return 'denied'

    def lock(self):
        self._locked = True
        self._active_layer = None

    @property
    def is_locked(self) -> bool:
        return self._locked

    @property
    def active_layer(self) -> Optional[str]:
        return self._active_layer

    def _active_store(self) -> Dict[str, DeniableFile]:
        if self._locked or not self._active_layer:
            raise PermissionError("Volume is locked")
        return self._real_files if self._active_layer == 'real' else self._decoy_files

    def write(self, name: str, data: bytes) -> bool:
        store = self._active_store()
        used = sum(len(f.data) for f in store.values())
        if used + len(data) > self._size:
            return False
        if name in store:
            store[name].data = data
            store[name].modified = time.time()
        else:
            store[name] = DeniableFile(name=name, data=data)
        return True

    def read(self, name: str) -> Optional[bytes]:
        store = self._active_store()
        f = store.get(name)
        return f.data if f else None

    def delete(self, name: str) -> bool:
        store = self._active_store()
        if name in store:
            store[name].data = b'\x00' * len(store[name].data)
            del store[name]
            return True
        return False

    def list_files(self) -> List[str]:
        return list(self._active_store().keys())

    def file_count(self) -> int:
        return len(self._active_store())

    def used_space(self) -> int:
        return sum(len(f.data) for f in self._active_store().values())

    def free_space(self) -> int:
        return self._size - self.used_space()

    def exists(self, name: str) -> bool:
        return name in self._active_store()

    def export_volume(self) -> bytes:
        noise = os.urandom(self._size)
        header = self.MAGIC + struct.pack('>BQ', self.VERSION, self._size)
        header += self._real_salt + self._decoy_salt
        header = header.ljust(self.HEADER_SIZE, b'\x00')
        return header + noise

    @property
    def volume_size(self) -> int:
        return self._size

    def __repr__(self):
        state = "LOCKED" if self._locked else f"OPEN:{self._active_layer}"
        return f"<DeniableVolume {state} {self._size}B>"
