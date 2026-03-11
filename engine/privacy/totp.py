""""2FA TOTP — Google Authenticator compatible."""
import os, struct, hmac, hashlib, time, base64


class TOTP:
    PERIOD = 30
    DIGITS = 6

    def __init__(self, secret=None):
        self.secret = secret or base64.b32encode(os.urandom(20)).decode()

    def generate(self, timestamp=None):
        t = int((timestamp or time.time()) / self.PERIOD)
        msg = struct.pack(">Q", t)
        h = hmac.new(base64.b32decode(self.secret), msg, hashlib.sha1).digest()
        o = h[-1] & 0x0F
        code = struct.unpack(">I", h[o:o+4])[0] & 0x7FFFFFFF
        return str(code % (10 ** self.DIGITS)).zfill(self.DIGITS)

    def verify(self, code, window=1):
        now = time.time()
        for i in range(-window, window + 1):
            if self.generate(now + i * self.PERIOD) == code:
                return True
        return False

    @property
    def uri(self):
        return f"otpauth://totp/BridNet?secret={self.secret}&issuer=BridNet"
