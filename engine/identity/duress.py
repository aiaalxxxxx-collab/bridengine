"""BridEngine Duress Mode — Plausible Deniability.

Two PINs: real PIN opens real vault, duress PIN opens decoy.
Optional wipe PIN triggers PanicButton from engine.privacy.panic.

Vault file is always 512 bytes — impossible to tell if wipe PIN exists.
"""
import os, hashlib, hmac, struct
from typing import Tuple, Optional, Callable


class UnlockResult:
    REAL = "real"
    DECOY = "decoy"
    WIPE = "wipe"
    FAILED = "failed"


class DuressMode:
    """Dual-vault system with plausible deniability.

    Usage:
        duress = DuressMode("data/", on_wipe=panic_button.trigger)
        duress.setup("1847", "0000", wipe_pin="6666")

        result, key = duress.unlock(entered_pin)
        if result == UnlockResult.REAL: ...
        elif result == UnlockResult.DECOY: ...  # show fake data
        elif result == UnlockResult.WIPE: ...    # everything gone
    """
    SALT_SIZE = 32
    KEY_SIZE = 32
    KDF_ITERATIONS = 100_000
    HEADER_MAGIC = b'BRID'
    VERSION = 1
    VAULT_SIZE = 512  # Fixed size — no metadata leaks

    def __init__(self, data_dir='.', on_wipe=None):
        self._data_dir = data_dir
        self._vault_path = os.path.join(data_dir, 'vault.brid')
        self._on_wipe = on_wipe

    @property
    def is_setup(self):
        return os.path.exists(self._vault_path)

    def setup(self, real_pin: str, decoy_pin: str,
              wipe_pin: str = None, on_wipe: Callable = None) -> bool:
        if real_pin == decoy_pin:
            raise ValueError("Real and decoy PINs must differ")
        if wipe_pin and wipe_pin in (real_pin, decoy_pin):
            raise ValueError("Wipe PIN must be unique")
        if on_wipe:
            self._on_wipe = on_wipe

        rs, ds = os.urandom(32), os.urandom(32)
        ws = os.urandom(32) if wipe_pin else b''
        rk = self._kdf(real_pin, rs)
        dk = self._kdf(decoy_pin, ds)
        wk = self._kdf(wipe_pin, ws) if wipe_pin else b''

        # Build vault: always same size, always 3 sections
        buf = bytearray(self.HEADER_MAGIC + struct.pack('BB', self.VERSION, 0))
        buf += rs + self._chk(rk)
        buf += ds + self._chk(dk)
        # Wipe section: random data if no wipe PIN (indistinguishable)
        buf += (ws + self._chk(wk)) if ws else (os.urandom(32) + os.urandom(32))
        buf += os.urandom(max(0, self.VAULT_SIZE - len(buf)))

        os.makedirs(self._data_dir, exist_ok=True)
        with open(self._vault_path, 'wb') as f:
            f.write(bytes(buf[:self.VAULT_SIZE]))
        return True

    def unlock(self, pin: str) -> Tuple[str, Optional[bytes]]:
        if not os.path.exists(self._vault_path):
            return UnlockResult.FAILED, None
        with open(self._vault_path, 'rb') as f:
            v = f.read()
        if len(v) < self.VAULT_SIZE or v[:4] != self.HEADER_MAGIC:
            return UnlockResult.FAILED, None

        o = 6
        rs, rc = v[o:o+32], v[o+32:o+64]; o += 64
        ds, dc = v[o:o+32], v[o+32:o+64]; o += 64
        ws, wc = v[o:o+32], v[o+32:o+64]

        # Check wipe first (fast destruction)
        wk = self._kdf(pin, ws)
        if hmac.compare_digest(self._chk(wk), wc):
            self._wipe()
            return UnlockResult.WIPE, None

        # Check real
        rk = self._kdf(pin, rs)
        if hmac.compare_digest(self._chk(rk), rc):
            return UnlockResult.REAL, rk

        # Check decoy
        dk = self._kdf(pin, ds)
        if hmac.compare_digest(self._chk(dk), dc):
            return UnlockResult.DECOY, dk

        return UnlockResult.FAILED, None

    def _wipe(self):
        """Destroy vault + call PanicButton if linked."""
        # Secure overwrite vault
        if os.path.exists(self._vault_path):
            sz = os.path.getsize(self._vault_path)
            with open(self._vault_path, 'wb') as f:
                f.write(os.urandom(sz))
            os.remove(self._vault_path)
        # Wipe sensitive files in data dir
        for fn in os.listdir(self._data_dir):
            fp = os.path.join(self._data_dir, fn)
            if os.path.isfile(fp) and fn.endswith(('.db', '.key', '.brid')):
                with open(fp, 'wb') as f:
                    f.write(os.urandom(os.path.getsize(fp)))
                os.remove(fp)
        # Call PanicButton.trigger() or custom callback
        if self._on_wipe:
            try: self._on_wipe()
            except: pass

    @classmethod
    def _kdf(cls, pin, salt):
        if not pin or not salt: return b''
        return hashlib.pbkdf2_hmac(
            'sha256', pin.encode(), salt,
            cls.KDF_ITERATIONS, dklen=cls.KEY_SIZE)

    @staticmethod
    def _chk(key):
        return hashlib.sha256(b"bridnet-vault-check:" + key).digest()
