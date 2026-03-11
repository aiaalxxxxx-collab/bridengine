"""BridEngine #18: Tamper-Evident Log (Merkle Tree).

Append-only log where every entry is hash-chained.
Impossible to modify history without detection.
"""
import time, hashlib, json, struct, os
from typing import List, Optional, Dict


class MerkleEntry:
    """Single log entry with hash chain."""

    __slots__ = ('index', 'timestamp', 'action', 'data',
                 'prev_hash', 'entry_hash')

    def __init__(self, index: int, action: str, data: dict,
                 prev_hash: str):
        self.index = index
        self.timestamp = time.time()
        self.action = action
        self.data = data
        self.prev_hash = prev_hash
        self.entry_hash = self._compute_hash()

    def _compute_hash(self) -> str:
        content = f"{self.index}:{self.timestamp}:{self.action}:" \
                  f"{json.dumps(self.data, sort_keys=True)}:{self.prev_hash}"
        return hashlib.sha256(content.encode()).hexdigest()

    def to_dict(self) -> dict:
        return {
            'index': self.index, 'timestamp': self.timestamp,
            'action': self.action, 'data': self.data,
            'prev_hash': self.prev_hash, 'hash': self.entry_hash,
        }

    @classmethod
    def from_dict(cls, d: dict) -> 'MerkleEntry':
        entry = cls.__new__(cls)
        entry.index = d['index']
        entry.timestamp = d['timestamp']
        entry.action = d['action']
        entry.data = d['data']
        entry.prev_hash = d['prev_hash']
        entry.entry_hash = d['hash']
        return entry

    def verify(self) -> bool:
        return self.entry_hash == self._compute_hash()


class TamperLog:
    """Append-only tamper-evident log using hash chains.

    Usage:
        log = TamperLog()
        log.append("message_sent", {"to": "Bob", "text": "Hi"})
        log.append("message_read", {"by": "Bob"})
        assert log.verify_chain()  # True — no tampering
    """

    GENESIS_HASH = "0" * 64

    def __init__(self):
        self._entries: List[MerkleEntry] = []
        self._root_hash: str = self.GENESIS_HASH

    @property
    def length(self) -> int:
        return len(self._entries)

    @property
    def root_hash(self) -> str:
        return self._root_hash

    @property
    def entries(self) -> List[MerkleEntry]:
        return list(self._entries)

    def append(self, action: str, data: dict = None) -> MerkleEntry:
        """Add entry to log. Returns the new entry."""
        entry = MerkleEntry(
            index=len(self._entries),
            action=action,
            data=data or {},
            prev_hash=self._root_hash,
        )
        self._entries.append(entry)
        self._root_hash = entry.entry_hash
        return entry

    def verify_chain(self) -> bool:
        """Verify entire chain integrity. Returns False if tampered."""
        if not self._entries:
            return True

        prev = self.GENESIS_HASH
        for entry in self._entries:
            if entry.prev_hash != prev:
                return False
            if not entry.verify():
                return False
            prev = entry.entry_hash

        return self._root_hash == prev

    def verify_entry(self, index: int) -> bool:
        """Verify single entry + its chain link."""
        if index < 0 or index >= len(self._entries):
            return False
        entry = self._entries[index]
        if not entry.verify():
            return False
        if index > 0:
            return entry.prev_hash == self._entries[index - 1].entry_hash
        return entry.prev_hash == self.GENESIS_HASH

    def get_proof(self, index: int) -> Optional[List[str]]:
        """Get hash proof path for entry (for verification)."""
        if index < 0 or index >= len(self._entries):
            return None
        proof = []
        for i in range(index + 1):
            proof.append(self._entries[i].entry_hash)
        return proof

    def detect_tamper(self) -> Optional[int]:
        """Find first tampered entry index, or None if clean."""
        prev = self.GENESIS_HASH
        for entry in self._entries:
            if entry.prev_hash != prev or not entry.verify():
                return entry.index
            prev = entry.entry_hash
        return None

    def export(self) -> List[dict]:
        return [e.to_dict() for e in self._entries]

    def load(self, entries: List[dict]):
        self._entries = [MerkleEntry.from_dict(d) for d in entries]
        self._root_hash = self._entries[-1].entry_hash if self._entries else self.GENESIS_HASH

    def __len__(self):
        return len(self._entries)

    def __repr__(self):
        return f"TamperLog(entries={len(self._entries)}, root={self._root_hash[:16]}...)"
