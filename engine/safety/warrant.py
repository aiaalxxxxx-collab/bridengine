"""
BridEngine Feature #14 — Warrant Canary Page
"""
import time, hashlib, hmac, json, os
from dataclasses import dataclass, field
from typing import Optional, List

@dataclass
class CanaryStatement:
    text: str
    timestamp: float = field(default_factory=time.time)
    sequence: int = 0
    signature: str = ""
    valid: bool = True

class WarrantCanary:
    DEFAULT_TEXT = "We have NOT received any government requests for user data."
    UPDATE_INTERVAL = 86400 * 7

    def __init__(self, signing_key: Optional[bytes] = None):
        self._key = signing_key or os.urandom(32)
        self._statements: List[CanaryStatement] = []
        self._revoked = False
        self._sequence = 0
        self._last_update = 0.0
        self._custom_fields: dict = {}

    def _sign(self, data: str) -> str:
        return hmac.new(self._key, data.encode(), hashlib.sha256).hexdigest()

    def publish(self, text: Optional[str] = None) -> CanaryStatement:
        if self._revoked:
            raise RuntimeError("Canary has been revoked")
        self._sequence += 1
        body = text or self.DEFAULT_TEXT
        sig_data = f"{self._sequence}:{body}:{time.time()}"
        stmt = CanaryStatement(
            text=body, timestamp=time.time(), sequence=self._sequence,
            signature=self._sign(sig_data),
        )
        self._statements.append(stmt)
        self._last_update = stmt.timestamp
        return stmt

    def verify(self, statement: CanaryStatement) -> bool:
        if self._revoked:
            return False
        if not statement.signature:
            return False
        sig_data = f"{statement.sequence}:{statement.text}:{statement.timestamp}"
        expected = self._sign(sig_data)
        return hmac.compare_digest(statement.signature, expected)

    def revoke(self) -> bool:
        self._revoked = True
        for s in self._statements:
            s.valid = False
        return True

    @property
    def is_alive(self) -> bool:
        return not self._revoked

    @property
    def is_stale(self) -> bool:
        if not self._statements:
            return True
        return (time.time() - self._last_update) > self.UPDATE_INTERVAL

    @property
    def latest(self) -> Optional[CanaryStatement]:
        if self._revoked or not self._statements:
            return None
        return self._statements[-1]

    @property
    def statement_count(self) -> int:
        return len(self._statements)

    def set_field(self, key: str, value: str):
        self._custom_fields[key] = value

    def export_page(self) -> Optional[dict]:
        if self._revoked:
            return None
        latest = self.latest
        if not latest:
            return None
        return {
            'canary': latest.text, 'timestamp': latest.timestamp,
            'sequence': latest.sequence, 'signature': latest.signature,
            'custom': dict(self._custom_fields), 'status': 'ACTIVE',
        }

    def history(self) -> List[CanaryStatement]:
        return list(self._statements)
