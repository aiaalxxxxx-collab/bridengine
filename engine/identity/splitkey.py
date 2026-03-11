"""
BridEngine Feature #16 — Split-Key Authentication
Need 2-of-3 keys to authenticate (phone + seed + trusted contact).
"""
import os, hashlib, hmac, secrets, struct, time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict

@dataclass
class KeyShare:
    index: int
    data: bytes
    label: str
    created: float = field(default_factory=time.time)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.data).hexdigest()[:16]

class SplitKeyAuth:
    def __init__(self, threshold: int = 2, total: int = 3):
        if threshold > total or threshold < 2:
            raise ValueError("Need 2 <= threshold <= total")
        self._threshold = threshold
        self._total = total
        self._master_key: Optional[bytes] = None
        self._shares: List[KeyShare] = []
        self._verified = False
        self._attempts = 0
        self._max_attempts = 5
        self._locked = False
        self._lock_until = 0.0

    @property
    def threshold(self) -> int:
        return self._threshold

    @property
    def total_shares(self) -> int:
        return self._total

    @property
    def is_verified(self) -> bool:
        return self._verified

    @property
    def is_locked(self) -> bool:
        if self._locked and time.time() > self._lock_until:
            self._locked = False
        return self._locked

    @property
    def attempts(self) -> int:
        return self._attempts

    def generate(self, labels: Optional[List[str]] = None) -> List[KeyShare]:
        self._master_key = os.urandom(32)
        self._shares.clear()
        default_labels = ['phone', 'seed_phrase', 'trusted_contact']
        if labels and len(labels) >= self._total:
            default_labels = labels
        parts = []
        for i in range(self._total - 1):
            parts.append(os.urandom(32))
        last = self._master_key
        for p in parts:
            last = bytes(a ^ b for a, b in zip(last, p))
        parts.append(last)
        for i, p in enumerate(parts):
            label = default_labels[i] if i < len(default_labels) else f"share_{i}"
            share = KeyShare(index=i, data=p, label=label)
            self._shares.append(share)
        return list(self._shares)

    def get_verification_hash(self) -> str:
        if not self._master_key:
            return ""
        return hashlib.sha256(self._master_key).hexdigest()

    def authenticate(self, shares: List[KeyShare]) -> bool:
        if self.is_locked:
            return False
        if len(shares) < self._threshold:
            self._attempts += 1
            if self._attempts >= self._max_attempts:
                self._locked = True
                self._lock_until = time.time() + 300
            return False
        valid_shares = []
        for provided in shares:
            for stored in self._shares:
                if provided.index == stored.index and hmac.compare_digest(provided.data, stored.data):
                    valid_shares.append(stored)
                    break
        if len(valid_shares) >= self._threshold:
            self._verified = True
            self._attempts = 0
            return True
        self._attempts += 1
        if self._attempts >= self._max_attempts:
            self._locked = True
            self._lock_until = time.time() + 300
        return False

    def verify_share(self, share: KeyShare) -> bool:
        for s in self._shares:
            if s.index == share.index and hmac.compare_digest(s.data, share.data):
                return True
        return False

    def revoke_share(self, index: int) -> bool:
        for i, s in enumerate(self._shares):
            if s.index == index:
                self._shares[i] = KeyShare(index=index, data=os.urandom(32), label=s.label + "_REVOKED")
                self._verified = False
                return True
        return False

    def reset(self):
        self._verified = False
        self._attempts = 0
        self._locked = False

    def share_labels(self) -> List[str]:
        return [s.label for s in self._shares]
