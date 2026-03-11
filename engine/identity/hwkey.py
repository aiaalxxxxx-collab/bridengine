"""
BridEngine Feature #20 — Hardware Key Support
YubiKey / NFC hardware key as second factor for authentication.
"""
import os, hashlib, hmac, time, struct, secrets
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class HWKeyType(Enum):
    YUBIKEY = "yubikey"
    NFC = "nfc"
    FIDO2 = "fido2"
    TOTP = "totp"

class HWKeyState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    AUTHENTICATED = "authenticated"
    LOCKED = "locked"

@dataclass
class HWKeyInfo:
    key_type: HWKeyType
    serial: str
    firmware: str = "5.4.3"
    supports_fido2: bool = True
    supports_totp: bool = True

@dataclass
class HWChallenge:
    challenge: bytes
    timestamp: float = field(default_factory=time.time)
    expires: float = 60.0

    @property
    def is_expired(self) -> bool:
        return time.time() > self.timestamp + self.expires

class HardwareKeyManager:
    def __init__(self):
        self._registered_keys: Dict[str, dict] = {}
        self._state = HWKeyState.DISCONNECTED
        self._active_key: Optional[str] = None
        self._challenges: Dict[str, HWChallenge] = {}
        self._auth_count = 0
        self._failed_count = 0
        self._max_failures = 5
        self._callbacks: List = []

    @property
    def state(self) -> HWKeyState:
        return self._state

    @property
    def registered_count(self) -> int:
        return len(self._registered_keys)

    @property
    def auth_count(self) -> int:
        return self._auth_count

    @property
    def is_locked(self) -> bool:
        return self._state == HWKeyState.LOCKED

    def register_key(self, key_id: str, key_type: HWKeyType, public_key: bytes) -> bool:
        if key_id in self._registered_keys:
            return False
        self._registered_keys[key_id] = {
            'type': key_type, 'public_key': public_key,
            'registered': time.time(), 'last_used': None, 'use_count': 0,
        }
        return True

    def unregister_key(self, key_id: str) -> bool:
        if key_id in self._registered_keys:
            del self._registered_keys[key_id]
            return True
        return False

    def is_registered(self, key_id: str) -> bool:
        return key_id in self._registered_keys

    def connect(self, key_id: str) -> bool:
        if key_id not in self._registered_keys:
            return False
        if self._state == HWKeyState.LOCKED:
            return False
        self._state = HWKeyState.CONNECTED
        self._active_key = key_id
        return True

    def disconnect(self):
        self._state = HWKeyState.DISCONNECTED
        self._active_key = None

    def create_challenge(self, key_id: str) -> Optional[HWChallenge]:
        if key_id not in self._registered_keys:
            return None
        ch = HWChallenge(challenge=os.urandom(32))
        self._challenges[key_id] = ch
        return ch

    def verify_response(self, key_id: str, response: bytes) -> bool:
        if self._state == HWKeyState.LOCKED:
            return False
        ch = self._challenges.get(key_id)
        if not ch or ch.is_expired:
            return False
        key_data = self._registered_keys.get(key_id)
        if not key_data:
            return False
        expected = hmac.new(key_data['public_key'], ch.challenge, hashlib.sha256).digest()
        if hmac.compare_digest(response, expected):
            self._state = HWKeyState.AUTHENTICATED
            self._auth_count += 1
            self._failed_count = 0
            key_data['last_used'] = time.time()
            key_data['use_count'] += 1
            del self._challenges[key_id]
            return True
        self._failed_count += 1
        if self._failed_count >= self._max_failures:
            self._state = HWKeyState.LOCKED
        return False

    def generate_totp(self, key_id: str, secret: bytes, time_step: int = 30) -> Optional[str]:
        if key_id not in self._registered_keys:
            return None
        t = int(time.time()) // time_step
        msg = struct.pack('>Q', t)
        h = hmac.new(secret, msg, hashlib.sha1).digest()
        offset = h[-1] & 0x0F
        code = struct.unpack('>I', h[offset:offset+4])[0] & 0x7FFFFFFF
        return str(code % 1000000).zfill(6)

    def verify_totp(self, key_id: str, secret: bytes, code: str, window: int = 1) -> bool:
        for i in range(-window, window + 1):
            t = (int(time.time()) // 30) + i
            msg = struct.pack('>Q', t)
            h = hmac.new(secret, msg, hashlib.sha1).digest()
            offset = h[-1] & 0x0F
            c = struct.unpack('>I', h[offset:offset+4])[0] & 0x7FFFFFFF
            if str(c % 1000000).zfill(6) == code:
                return True
        return False

    def get_key_info(self, key_id: str) -> Optional[dict]:
        return self._registered_keys.get(key_id)

    def list_keys(self) -> List[str]:
        return list(self._registered_keys.keys())

    def reset_lock(self):
        if self._state == HWKeyState.LOCKED:
            self._state = HWKeyState.DISCONNECTED
            self._failed_count = 0
