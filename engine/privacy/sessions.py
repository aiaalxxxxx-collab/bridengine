""""Active Sessions — list devices, kill remote."""
import os, time


class SessionManager:
    def __init__(self, db=None):
        self.db = db
        self._sessions = {}

    def create(self, device, ip):
        sid = os.urandom(16)
        self._sessions[sid] = {
            "device": device, "ip": ip,
            "created": time.time(), "last_active": time.time()
        }
        return sid

    def touch(self, sid):
        if sid in self._sessions:
            self._sessions[sid]["last_active"] = time.time()

    def list_active(self):
        return [(sid, info) for sid, info in self._sessions.items()]

    def kill(self, sid):
        self._sessions.pop(sid, None)

    def kill_all_except(self, current_sid):
        self._sessions = {k: v for k, v in self._sessions.items() if k == current_sid}
