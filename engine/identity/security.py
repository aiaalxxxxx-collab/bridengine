"""BridEngine Security — 2FA TOTP, PIN, sessions."""
import time, hashlib, hmac, struct, secrets, logging
from typing import Dict, List, Optional

log = logging.getLogger("identity.security")

class TOTPAuth:
    def __init__(self, secret: bytes = None):
        self.secret = secret or secrets.token_bytes(20)
        self.digits = 6
        self.period = 30

    def generate(self, t: int = None) -> str:
        t = t or int(time.time())
        counter = t // self.period
        msg = struct.pack(">Q", counter)
        h = hmac.new(self.secret, msg, hashlib.sha1).digest()
        offset = h[-1] & 0x0F
        code = struct.unpack(">I", h[offset:offset+4])[0] & 0x7FFFFFFF
        return str(code % (10 ** self.digits)).zfill(self.digits)

    def verify(self, code: str, window: int = 1) -> bool:
        t = int(time.time())
        for i in range(-window, window + 1):
            if self.generate(t + i * self.period) == code:
                return True
        return False

class PINLock:
    def __init__(self):
        self._hash: Optional[str] = None
        self.attempts = 0
        self.max_attempts = 5
        self.locked_until = 0

    def set_pin(self, pin: str):
        self._hash = hashlib.sha256(pin.encode()).hexdigest()

    def verify(self, pin: str) -> bool:
        if time.time() < self.locked_until:
            return False
        if self._hash == hashlib.sha256(pin.encode()).hexdigest():
            self.attempts = 0
            return True
        self.attempts += 1
        if self.attempts >= self.max_attempts:
            self.locked_until = time.time() + 300
            self.attempts = 0
        return False

    @property
    def enabled(self) -> bool:
        return self._hash is not None

class Session:
    def __init__(self, device: str, ip: str = ""):
        self.id = secrets.token_hex(16)
        self.device = device
        self.ip = ip
        self.created = int(time.time())
        self.last_active = self.created

class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, Session] = {}

    def create(self, device: str, ip: str = "") -> Session:
        s = Session(device, ip)
        self.sessions[s.id] = s
        return s

    def terminate(self, session_id: str):
        self.sessions.pop(session_id, None)

    def terminate_all_except(self, current_id: str):
        self.sessions = {k: v for k, v in self.sessions.items() if k == current_id}

    def active(self) -> List[Session]:
        return sorted(self.sessions.values(), key=lambda s: s.last_active, reverse=True)
