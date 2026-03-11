""""Timed Messages — disappearing (TTL), scheduled, silent."""
import time, threading

TTL_OPTIONS = {
    "1min": 60, "5min": 300, "1h": 3600, "1d": 86400, "1w": 604800
}


class DisappearingManager:
    def __init__(self, db=None):
        self.db = db
        self._running = False

    def set_ttl(self, msg_id, seconds):
        if self.db:
            expires = int(time.time()) + seconds
            self.db.conn.execute("UPDATE messages SET ttl=? WHERE id=?", (expires, msg_id))
            self.db.conn.commit()

    def cleanup(self):
        now = int(time.time())
        if self.db:
            self.db.conn.execute("DELETE FROM messages WHERE ttl > 0 AND ttl < ?", (now,))
            self.db.conn.commit()

    def start_cleanup_loop(self, interval=10):
        self._running = True
        def loop():
            while self._running:
                self.cleanup()
                time.sleep(interval)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def stop(self):
        self._running = False


class ScheduledMessage:
    def __init__(self, chat_id, text, send_at):
        self.chat_id = chat_id
        self.text = text
        self.send_at = send_at

    @property
    def ready(self):
        return time.time() >= self.send_at


class SilentMessage:
    flag = 0x01  # no notification on recipient side
