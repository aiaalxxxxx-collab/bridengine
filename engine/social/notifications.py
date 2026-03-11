"""
engine/social/notifications.py — BOSS 34: Desktop notifications via plyer
"""

class NotificationManager:
    def __init__(self, enabled=True, preview=True):
        self.enabled = enabled
        self.preview = preview
        self.muted_peers = set()

    def notify(self, title, message, peer=None):
        if not self.enabled:
            return False
        if peer and peer in self.muted_peers:
            return False
        display_msg = message if self.preview else "New message"
        try:
            from plyer import notification
            notification.notify(title=title, message=display_msg, timeout=5)
            return True
        except ImportError:
            return self._fallback(title, display_msg)

    def _fallback(self, title, message):
        import sys
        if sys.platform == 'win32':
            try:
                from ctypes import windll
                windll.user32.MessageBeep(0x00000040)
                return True
            except Exception:
                pass
        return False

    def mute(self, peer):
        self.muted_peers.add(peer)

    def unmute(self, peer):
        self.muted_peers.discard(peer)