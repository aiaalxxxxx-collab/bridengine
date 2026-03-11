"""
BridEngine Feature #40 — Chat Backup & Restore
Encrypted local backup of all chats. Restore from backup.
"""
import os, time, hashlib, zlib, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class BackupState(Enum):
    IDLE = "idle"
    BACKING_UP = "backing_up"
    RESTORING = "restoring"
    COMPLETE = "complete"
    FAILED = "failed"

@dataclass
class BackupMeta:
    backup_id: str
    created: float = field(default_factory=time.time)
    size_bytes: int = 0
    compressed_bytes: int = 0
    chat_count: int = 0
    message_count: int = 0
    encrypted: bool = True
    checksum: str = ""

class ChatBackup:
    def __init__(self, encryption_key: bytes = None):
        self._key = encryption_key or os.urandom(32)
        self._state = BackupState.IDLE
        self._backups: Dict[str, BackupMeta] = {}
        self._data_store: Dict[str, bytes] = {}
        self._last_backup: float = 0.0

    @property
    def state(self) -> BackupState:
        return self._state

    @property
    def backup_count(self) -> int:
        return len(self._backups)

    @property
    def last_backup_time(self) -> float:
        return self._last_backup

    def create_backup(self, chats: Dict[str, List[dict]]) -> Optional[BackupMeta]:
        self._state = BackupState.BACKING_UP
        try:
            json_data = json.dumps(chats, default=str).encode()
            compressed = zlib.compress(json_data, 9)
            encrypted = self._xor_encrypt(compressed, self._key)
            checksum = hashlib.sha256(encrypted).hexdigest()[:16]
            bid = hashlib.sha256(os.urandom(16)).hexdigest()[:12]
            msg_count = sum(len(msgs) for msgs in chats.values())
            meta = BackupMeta(
                backup_id=bid, size_bytes=len(json_data),
                compressed_bytes=len(encrypted), chat_count=len(chats),
                message_count=msg_count, checksum=checksum,
            )
            self._backups[bid] = meta
            self._data_store[bid] = encrypted
            self._state = BackupState.COMPLETE
            self._last_backup = time.time()
            return meta
        except Exception:
            self._state = BackupState.FAILED
            return None

    def restore_backup(self, backup_id: str) -> Optional[Dict]:
        if backup_id not in self._data_store:
            self._state = BackupState.FAILED
            return None
        self._state = BackupState.RESTORING
        try:
            encrypted = self._data_store[backup_id]
            meta = self._backups[backup_id]
            verify = hashlib.sha256(encrypted).hexdigest()[:16]
            if verify != meta.checksum:
                self._state = BackupState.FAILED
                return None
            decrypted = self._xor_encrypt(encrypted, self._key)
            decompressed = zlib.decompress(decrypted)
            data = json.loads(decompressed)
            self._state = BackupState.COMPLETE
            return data
        except Exception:
            self._state = BackupState.FAILED
            return None

    def delete_backup(self, backup_id: str) -> bool:
        if backup_id in self._backups:
            del self._backups[backup_id]
            self._data_store.pop(backup_id, None)
            return True
        return False

    def list_backups(self) -> List[BackupMeta]:
        return sorted(self._backups.values(), key=lambda b: b.created, reverse=True)

    def get_meta(self, backup_id: str) -> Optional[BackupMeta]:
        return self._backups.get(backup_id)

    def verify_backup(self, backup_id: str) -> bool:
        data = self._data_store.get(backup_id)
        meta = self._backups.get(backup_id)
        if not data or not meta:
            return False
        return hashlib.sha256(data).hexdigest()[:16] == meta.checksum

    def total_size(self) -> int:
        return sum(len(d) for d in self._data_store.values())

    def _xor_encrypt(self, data: bytes, key: bytes) -> bytes:
        expanded = (key * ((len(data) // len(key)) + 1))[:len(data)]
        return bytes(a ^ b for a, b in zip(data, expanded))

    def export_key(self) -> bytes:
        return self._key
