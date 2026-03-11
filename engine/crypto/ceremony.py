"""
BridEngine Feature #15 — Key Ceremony
In-person key verification via QR code + ultrasonic audio channel.
"""
import os, hashlib, hmac, time, struct, json
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from enum import Enum

class CeremonyChannel(Enum):
    QR = "qr"
    ULTRASONIC = "ultrasonic"
    NFC = "nfc"
    MANUAL = "manual"

class CeremonyState(Enum):
    INIT = "init"
    QR_SHOWN = "qr_shown"
    QR_SCANNED = "qr_scanned"
    AUDIO_SENT = "audio_sent"
    AUDIO_RECEIVED = "audio_received"
    VERIFIED = "verified"
    FAILED = "failed"

@dataclass
class CeremonyResult:
    success: bool
    channels_used: List[CeremonyChannel]
    fingerprint: str
    timestamp: float = field(default_factory=time.time)
    peer_id: bytes = b''

class KeyCeremony:
    ULTRASONIC_FREQ = 18500

    def __init__(self, my_pubkey: bytes, my_privkey: Optional[bytes] = None):
        self._pubkey = my_pubkey
        self._privkey = my_privkey or os.urandom(32)
        self._state = CeremonyState.INIT
        self._peer_pubkey: Optional[bytes] = None
        self._channels_verified: List[CeremonyChannel] = []
        self._nonce = os.urandom(16)
        self._peer_nonce: Optional[bytes] = None
        self._result: Optional[CeremonyResult] = None
        self._started = 0.0

    @property
    def state(self) -> CeremonyState:
        return self._state

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self._pubkey).hexdigest()[:16].upper()

    def generate_qr_payload(self) -> bytes:
        self._state = CeremonyState.QR_SHOWN
        self._started = time.time()
        return self._pubkey + self._nonce

    def scan_qr_payload(self, payload: bytes) -> bool:
        if len(payload) < 48:
            self._state = CeremonyState.FAILED
            return False
        self._peer_pubkey = payload[:32]
        self._peer_nonce = payload[32:48]
        self._state = CeremonyState.QR_SCANNED
        self._channels_verified.append(CeremonyChannel.QR)
        return True

    def generate_ultrasonic_payload(self) -> bytes:
        if not self._peer_pubkey:
            return b''
        shared = hashlib.sha256(self._pubkey + self._peer_pubkey + self._nonce).digest()
        self._state = CeremonyState.AUDIO_SENT
        return shared[:16]

    def verify_ultrasonic_payload(self, received: bytes) -> bool:
        if not self._peer_pubkey or not self._peer_nonce:
            self._state = CeremonyState.FAILED
            return False
        expected = hashlib.sha256(self._peer_pubkey + self._pubkey + self._peer_nonce).digest()[:16]
        if hmac.compare_digest(received, expected):
            self._state = CeremonyState.AUDIO_RECEIVED
            self._channels_verified.append(CeremonyChannel.ULTRASONIC)
            return True
        self._state = CeremonyState.FAILED
        return False

    def verify_manual(self, peer_fingerprint: str) -> bool:
        if not self._peer_pubkey:
            return False
        expected = hashlib.sha256(self._peer_pubkey).hexdigest()[:16].upper()
        if peer_fingerprint.upper() == expected:
            self._channels_verified.append(CeremonyChannel.MANUAL)
            return True
        return False

    def complete(self) -> CeremonyResult:
        success = len(self._channels_verified) >= 1
        if success:
            self._state = CeremonyState.VERIFIED
        fp = ""
        if self._peer_pubkey:
            combined = self._pubkey + self._peer_pubkey
            fp = hashlib.sha256(combined).hexdigest()[:32].upper()
        self._result = CeremonyResult(
            success=success, channels_used=list(self._channels_verified),
            fingerprint=fp, peer_id=self._peer_pubkey or b'',
        )
        return self._result

    @property
    def channels_verified(self) -> int:
        return len(self._channels_verified)

    @property
    def is_complete(self) -> bool:
        return self._state == CeremonyState.VERIFIED

    def reset(self):
        self._state = CeremonyState.INIT
        self._peer_pubkey = None
        self._channels_verified.clear()
        self._nonce = os.urandom(16)
        self._result = None
