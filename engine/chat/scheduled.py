"""
engine/chat/scheduled.py — BOSS 9: Scheduled messages
"""
import time, asyncio

class ScheduledManager:
    def __init__(self, db, messaging):
        self.db = db
        self.messaging = messaging

    def schedule(self, peer, text, send_at, **kw):
        if send_at <= time.time():
            return self.messaging.send(peer, text, **kw)
        return self.messaging.send(peer, text, scheduled_at=send_at, **kw)

    def cancel(self, mid):
        self.db.remove_scheduled(mid)

    def list_pending(self):
        return self.db.get_all_scheduled()

    async def loop(self, interval=10):
        while True:
            now = int(time.time())
            ready = self.db.get_ready_scheduled(now)
            for msg in ready:
                msg.scheduled_at = None
                self.messaging._deliver(msg)
                self.db.remove_scheduled(msg.mid)
            await asyncio.sleep(interval)