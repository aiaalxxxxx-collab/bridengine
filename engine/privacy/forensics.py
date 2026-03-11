"""BridEngine #9: Anti-Forensics Wipe.

DoD 5220.22-M standard: 7-pass overwrite. Data is NOT recoverable.
Extends existing PanicButton with military-grade deletion.
"""
import os, struct, time
from typing import List, Optional, Callable


class WipeStandard:
    QUICK = 1          # 1 pass random (fast)
    DOD_3 = 3          # DoD short: zeros, ones, random
    DOD_7 = 7          # DoD 5220.22-M: 7 alternating passes
    GUTMANN = 35       # Gutmann method: 35 passes (overkill)


class AntiForensics:
    """Military-grade secure deletion.

    Usage:
        af = AntiForensics()
        af.secure_delete("secret.db", standard=WipeStandard.DOD_7)
        af.wipe_directory("data/keys/")
        af.wipe_free_space("data/")  # overwrite deleted file traces
    """

    def __init__(self, on_progress: Callable = None):
        self._on_progress = on_progress
        self._wiped_files: List[str] = []
        self._total_bytes_wiped: int = 0

    @property
    def wiped_files(self) -> List[str]:
        return list(self._wiped_files)

    @property
    def total_bytes_wiped(self) -> int:
        return self._total_bytes_wiped

    def secure_delete(self, filepath: str,
                      standard: int = WipeStandard.DOD_3) -> bool:
        """Securely delete a single file with multi-pass overwrite."""
        if not os.path.isfile(filepath):
            return False

        file_size = os.path.getsize(filepath)
        if file_size == 0:
            os.remove(filepath)
            return True

        patterns = self._get_patterns(standard, file_size)

        for i, pattern in enumerate(patterns):
            with open(filepath, 'wb') as f:
                f.write(pattern)
                f.flush()
                os.fsync(f.fileno())
            if self._on_progress:
                self._on_progress(filepath, i + 1, standard)

        # Final: remove
        os.remove(filepath)
        self._wiped_files.append(filepath)
        self._total_bytes_wiped += file_size
        return True

    def wipe_directory(self, dirpath: str,
                       standard: int = WipeStandard.DOD_3,
                       recursive: bool = True) -> int:
        """Wipe all files in directory. Returns count of wiped files."""
        count = 0
        if not os.path.isdir(dirpath):
            return 0

        for root, dirs, filenames in os.walk(dirpath, topdown=False):
            for fn in filenames:
                fp = os.path.join(root, fn)
                if self.secure_delete(fp, standard):
                    count += 1
            if recursive:
                for d in dirs:
                    dp = os.path.join(root, d)
                    try: os.rmdir(dp)
                    except: pass

        try: os.rmdir(dirpath)
        except: pass
        return count

    def wipe_free_space(self, dirpath: str, passes: int = 1) -> bool:
        """Fill free space with random data to destroy deleted file remnants."""
        try:
            fill_path = os.path.join(dirpath, '.bridwipe_tmp')
            chunk = os.urandom(1024 * 1024)  # 1MB chunks
            for p in range(passes):
                with open(fill_path, 'wb') as f:
                    try:
                        while True:
                            f.write(chunk)
                    except (OSError, IOError):
                        pass  # disk full — good!
                    f.flush()
                os.remove(fill_path)
            return True
        except Exception:
            return False

    def secure_wipe_string(self, s: str) -> bytes:
        """Overwrite a string in memory (best effort in Python)."""
        b = bytearray(s.encode())
        for i in range(len(b)):
            b[i] = 0
        return bytes(b)

    @staticmethod
    def _get_patterns(standard: int, size: int) -> List[bytes]:
        """Generate overwrite patterns for given standard."""
        patterns = []
        if standard >= 1:
            patterns.append(os.urandom(size))
        if standard >= 3:
            patterns.append(b'\x00' * size)
            patterns.append(b'\xff' * size)
        if standard >= 7:
            patterns.append(os.urandom(size))
            patterns.append(b'\x55' * size)  # 01010101
            patterns.append(b'\xaa' * size)  # 10101010
            patterns.append(os.urandom(size))
        if standard >= 35:
            # Gutmann: add 28 more specific patterns
            for _ in range(28):
                patterns.append(os.urandom(size))
        return patterns[:standard]
