"""BridEngine #17: Ephemeral Identity.

One-time account for a single conversation — then self-destructs.
No traces, no history, no recovery possible.
"""
import os, time, hashlib, hmac
from typing import Optional


class EphemeralIdentity:
    """Disposable identity for anonymous conversations.

    Usage:
        eph = EphemeralIdentity.create(ttl_hours=1)
        # ... use eph.public_key to chat ...
        eph.destroy()  # or auto-destroys after TTL
    """

    def __init__(self, private_key: bytes, ttl_seconds: float = 3600):
        self._priv = private_key
        self._pub = hashlib.sha256(b"eph-pub:" + private_key).digest()
        self._created = time.time()
        self._ttl = ttl_seconds
        self._destroyed = False
        self._message_count = 0
        self._max_messages = 0  # 0 = unlimited

    @classmethod
    def create(cls, ttl_hours: float = 1.0, max_messages: int = 0) -> 'EphemeralIdentity':
        eph = cls(os.urandom(32), ttl_hours * 3600)
        eph._max_messages = max_messages
        return eph

    # ── Properties ──────────────────────────────────────
    @property
    def public_key(self) -> bytes:
        if self._destroyed: raise RuntimeError("Identity destroyed")
        return self._pub

    @property
    def is_alive(self) -> bool:
        if self._destroyed: return False
        if time.time() > self._created + self._ttl:
            self.destroy(); return False
        if self._max_messages > 0 and self._message_count >= self._max_messages:
            self.destroy(); return False
        return True

    @property
    def time_remaining(self) -> float:
        if self._destroyed: return 0
        return max(0, (self._created + self._ttl) - time.time())

    @property
    def message_count(self) -> int:
        return self._message_count

    @property
    def is_destroyed(self) -> bool:
        return self._destroyed

    # ── Operations ──────────────────────────────────────
    def sign(self, data: bytes) -> bytes:
        if not self.is_alive:
            raise RuntimeError("Identity expired")
        self._message_count += 1
        return hmac.new(self._priv, data, hashlib.sha256).digest()

    def verify(self, data: bytes, signature: bytes) -> bool:
        expected = hmac.new(self._priv, data, hashlib.sha256).digest()
        return hmac.compare_digest(expected, signature)

    def destroy(self):
        """Permanently destroy this identity. No recovery."""
        self._priv = os.urandom(32)  # overwrite key
        self._pub = os.urandom(32)
        self._destroyed = True

    def extend(self, hours: float):
        """Extend TTL (only if still alive)."""
        if self.is_alive:
            self._ttl += hours * 3600

    def __repr__(self):
        status = "DEAD" if self._destroyed else f"{self.time_remaining:.0f}s left"
        return f"EphemeralIdentity({status}, msgs={self._message_count})"
