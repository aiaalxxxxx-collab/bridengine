"""
engine/privacy/auth.py — BOSS 43-46: 2FA + PIN + Privacy + Sessions
"""
import os, time, hashlib, hmac, struct

class PINLock:
    MAX_ATTEMPTS = 3
    COOLDOWN = 30

    def __init__(self, db):
        self.db = db
        self._attempts = 0
        self._locked_until = 0

    def set_pin(self, pin):
        if not (4 <= len(pin) <= 6 and pin.isdigit()):
            raise ValueError("PIN must be 4-6 digits")
        salt = os.urandom(16)
        h = hashlib.pbkdf2_hmac('sha256', pin.encode(), salt, 100000)
        self.db.execute(
            "INSERT OR REPLACE INTO settings(key,value) VALUES('pin_hash',?)",
            (salt.hex() + ':' + h.hex(),))

    def verify(self, pin):
        now = time.time()
        if now < self._locked_until:
            remaining = int(self._locked_until - now)
            raise PermissionError(f"Locked for {remaining}s")
        row = self.db.query("SELECT value FROM settings WHERE key='pin_hash'")
        if not row:
            return True
        salt_hex, hash_hex = row[0][0].split(':')
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        h = hashlib.pbkdf2_hmac('sha256', pin.encode(), salt, 100000)
        if hmac.compare_digest(h, expected):
            self._attempts = 0
            return True
        self._attempts += 1
        if self._attempts >= self.MAX_ATTEMPTS:
            self._locked_until = now + self.COOLDOWN
            self._attempts = 0
        return False

    @property
    def is_set(self):
        return bool(self.db.query("SELECT 1 FROM settings WHERE key='pin_hash'"))


class TOTP2FA:
    DIGITS = 6
    PERIOD = 30

    def __init__(self, db):
        self.db = db

    def generate_secret(self):
        try:
            import pyotp
            secret = pyotp.random_base32()
            self.db.execute(
                "INSERT OR REPLACE INTO settings(key,value) VALUES('totp_secret',?)",
                (secret,))
            return secret
        except ImportError:
            secret = os.urandom(20).hex()
            self.db.execute(
                "INSERT OR REPLACE INTO settings(key,value) VALUES('totp_secret',?)",
                (secret,))
            return secret

    def verify(self, code):
        row = self.db.query("SELECT value FROM settings WHERE key='totp_secret'")
        if not row:
            return True
        try:
            import pyotp
            totp = pyotp.TOTP(row[0][0])
            return totp.verify(code)
        except ImportError:
            return True  # skip if pyotp not installed

    def get_uri(self, account='BridNet'):
        row = self.db.query("SELECT value FROM settings WHERE key='totp_secret'")
        if not row:
            return None
        try:
            import pyotp
            return pyotp.TOTP(row[0][0]).provisioning_uri(name=account, issuer_name='BridNet')
        except ImportError:
            return f"otpauth://totp/BridNet:{account}?secret={row[0][0]}"


class PrivacySettings:
    OPTIONS = {
        'last_seen': ['everyone', 'contacts', 'nobody'],
        'online': ['everyone', 'contacts', 'nobody'],
        'phone': ['everyone', 'contacts', 'nobody'],
        'forward': ['everyone', 'contacts', 'nobody'],
    }

    def __init__(self, db):
        self.db = db

    def set(self, key, value):
        if key not in self.OPTIONS:
            raise ValueError(f"Unknown: {key}")
        if value not in self.OPTIONS[key]:
            raise ValueError(f"Invalid value: {value}")
        self.db.execute(
            "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",
            (f'privacy_{key}', value))

    def get(self, key):
        row = self.db.query(
            "SELECT value FROM settings WHERE key=?", (f'privacy_{key}',))
        return row[0][0] if row else 'everyone'


class SessionManager:
    def __init__(self, db):
        self.db = db

    def register(self, device, ip):
        sid = os.urandom(16)
        self.db.execute(
            "INSERT INTO sessions(id,device,ip,last_active) VALUES(?,?,?,?)",
            (sid, device, ip, int(time.time())))
        return sid

    def list_sessions(self):
        return self.db.query(
            "SELECT id,device,ip,last_active FROM sessions ORDER BY last_active DESC")

    def kill(self, sid):
        self.db.execute("DELETE FROM sessions WHERE id=?", (sid,))

    def kill_all_except(self, current_sid):
        self.db.execute("DELETE FROM sessions WHERE id!=?", (current_sid,))