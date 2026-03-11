"""Boss 49: RELAY SERVER."""
import time, secrets
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class EncryptedBlob:
    blob_id: str
    peer_id: int
    data: bytes
    ttl: int = 2592000  # 30 days
    created: float = field(default_factory=time.time)
    fetched: bool = False
    @property
    def is_expired(self) -> bool:
        return time.time() > self.created + self.ttl

class RelayServer:
    def __init__(self, max_relays: int = 3):
        self.max_relays = max_relays
        self._store: Dict[str, EncryptedBlob] = {}
        self._by_peer: Dict[int, List[str]] = {}

    def store(self, peer_id: int, data: bytes, ttl: int = 2592000) -> EncryptedBlob:
        blob = EncryptedBlob(blob_id=secrets.token_hex(16), peer_id=peer_id, data=data, ttl=ttl)
        self._store[blob.blob_id] = blob
        self._by_peer.setdefault(peer_id, []).append(blob.blob_id)
        return blob

    def fetch(self, peer_id: int) -> List[EncryptedBlob]:
        ids = self._by_peer.get(peer_id, [])
        result = []
        for bid in ids:
            blob = self._store.get(bid)
            if blob and not blob.is_expired:
                blob.fetched = True
                result.append(blob)
        return result

    def cleanup_expired(self) -> int:
        expired = [k for k, v in self._store.items() if v.is_expired]
        for k in expired:
            peer = self._store[k].peer_id
            del self._store[k]
            if peer in self._by_peer:
                self._by_peer[peer] = [b for b in self._by_peer[peer] if b != k]
        return len(expired)

    @property
    def stored_count(self) -> int:
        return len(self._store)
