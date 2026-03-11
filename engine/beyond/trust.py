"""BridEngine Trust Web — QR verify, trust chain."""
import hashlib, logging
from typing import Dict, Set
from enum import IntEnum

log = logging.getLogger("beyond.trust")

class TrustLevel(IntEnum):
    UNKNOWN = 0
    KNOWN = 1
    VERIFIED = 2
    BLOCKED = -1

class TrustWeb:
    def __init__(self, db):
        self.db = db
        self.trust: Dict[bytes, TrustLevel] = {}
        self.verified_by: Dict[bytes, Set[bytes]] = {}

    def verify(self, my_id: bytes, peer_id: bytes):
        self.trust[peer_id] = TrustLevel.VERIFIED
        self.verified_by.setdefault(peer_id, set()).add(my_id)
        log.info(f"verified {peer_id.hex()[:8]}")

    def block(self, peer_id: bytes):
        self.trust[peer_id] = TrustLevel.BLOCKED

    def unblock(self, peer_id: bytes):
        self.trust[peer_id] = TrustLevel.KNOWN

    def get_level(self, peer_id: bytes) -> TrustLevel:
        return self.trust.get(peer_id, TrustLevel.UNKNOWN)

    def is_verified(self, peer_id: bytes) -> bool:
        return self.get_level(peer_id) == TrustLevel.VERIFIED

    def chain_verified(self, peer_id: bytes) -> int:
        visited = set()
        queue = [peer_id]
        depth = 0
        while queue and depth < 5:
            nxt = []
            for p in queue:
                if p in visited:
                    continue
                visited.add(p)
                nxt.extend(self.verified_by.get(p, set()))
            queue = nxt
            depth += 1
        return len(visited)

    def mutual_verified(self, a: bytes, b: bytes) -> bool:
        return (self.is_verified(b) and
                a in self.verified_by.get(b, set()))

    def generate_fingerprint(self, pubkey: bytes) -> str:
        h = hashlib.sha256(pubkey).hexdigest()
        return " ".join(h[i:i+5] for i in range(0, 60, 5))
