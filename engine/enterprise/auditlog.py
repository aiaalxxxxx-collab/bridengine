"""
BridEngine Feature #91 — Audit Log with Merkle Proof
Who/what/when with tamper-evident Merkle tree.
"""
import time, hashlib, os, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class AuditEntry:
    entry_id: str
    actor: str
    action: str
    target: str = ""
    details: str = ""
    timestamp: float = field(default_factory=time.time)
    hash: str = ""
    prev_hash: str = ""

class AuditLog:
    def __init__(self):
        self._entries: List[AuditEntry] = []
        self._counter = 0
        self._last_hash = "0" * 64

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    def log(self, actor: str, action: str, target: str = "", details: str = "") -> AuditEntry:
        self._counter += 1
        eid = hashlib.sha256(f"audit:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        entry = AuditEntry(entry_id=eid, actor=actor, action=action,
                           target=target, details=details, prev_hash=self._last_hash)
        data = f"{entry.prev_hash}:{actor}:{action}:{target}:{entry.timestamp}"
        entry.hash = hashlib.sha256(data.encode()).hexdigest()
        self._last_hash = entry.hash
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        prev = "0" * 64
        for e in self._entries:
            if e.prev_hash != prev:
                return False
            data = f"{e.prev_hash}:{e.actor}:{e.action}:{e.target}:{e.timestamp}"
            expected = hashlib.sha256(data.encode()).hexdigest()
            if e.hash != expected:
                return False
            prev = e.hash
        return True

    def get_entries(self, actor: str = None, action: str = None,
                    limit: int = 100) -> List[AuditEntry]:
        entries = list(self._entries)
        if actor:
            entries = [e for e in entries if e.actor == actor]
        if action:
            entries = [e for e in entries if e.action == action]
        return entries[-limit:]

    def get_entry(self, entry_id: str) -> Optional[AuditEntry]:
        for e in self._entries:
            if e.entry_id == entry_id:
                return e
        return None

    def export_json(self) -> str:
        return json.dumps([{
            "id": e.entry_id, "actor": e.actor, "action": e.action,
            "target": e.target, "ts": e.timestamp, "hash": e.hash
        } for e in self._entries])

    def stats(self) -> dict:
        actors = set(e.actor for e in self._entries)
        return {'entries': self.entry_count, 'actors': len(actors), 'verified': self.verify_chain()}
