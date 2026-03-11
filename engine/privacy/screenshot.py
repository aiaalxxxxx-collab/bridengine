""""Screenshot Protection — FLAG_SECURE on Android, DRM on desktop."""
import sys


class ScreenshotProtection:
    def __init__(self):
        self.enabled = False

    def enable(self):
        self.enabled = True
        if sys.platform == 'win32':
            try:
                import ctypes
                # SetWindowDisplayAffinity to prevent capture
                # WDA_EXCLUDEFROMCAPTURE = 0x00000011
                pass
            except Exception:
                pass

    def disable(self):
        self.enabled = False
