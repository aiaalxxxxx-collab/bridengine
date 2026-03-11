""""PIN Lock + Biometrics — 4-6 digit, lock screen."""
import hashlib, time


class PinLock:
    def __init__(self):
        self._pin_hash = None
        self.locked = False
        self.auto_lock_timeout = 300  # 5 min
        self._last_activity = time.time()
        self.failed_attempts = 0

    def set_pin(self, pin: str):
        self._pin_hash = hashlib.sha256(pin.encode()).hexdigest()

    def verify(self, pin: str) -> bool:
        if self._pin_hash is None:
            return True
        ok = hashlib.sha256(pin.encode()).hexdigest() == self._pin_hash
        if ok:
            self.locked = False
            self.failed_attempts = 0
            self._last_activity = time.time()
        else:
            self.failed_attempts += 1
        return ok

    def check_auto_lock(self):
        if self._pin_hash and time.time() - self._last_activity > self.auto_lock_timeout:
            self.locked = True

    def touch(self):
        self._last_activity = time.time()

    @property
    def is_locked_out(self):
        return self.failed_attempts >= 5
