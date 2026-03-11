"""
engine/chat/disappearing.py — BOSS 8: Disappearing messages
"""
import time, asyncio

TTL_OPTIONS = {
    '5s':    5,
    '1min':  60,
    '1hour': 3600,
    '1day':  86400,
    '1week': 604800,
    'off':   0,
}

class DisappearingManager:
    def __init__(self, db):
        self.db = db

    def set_ttl(self, peer, ttl_key):
        if ttl_key not in TTL_OPTIONS:
            raise ValueError(f"Invalid TTL: {ttl_key}")
        self.db.set_chat_ttl(peer, TTL_OPTIONS[ttl_key])

    def get_ttl(self, peer):
        return self.db.get_chat_ttl(peer)

    def stamp_message(self, msg):
        ttl = self.get_ttl(msg.peer)
        if ttl > 0:
            msg.disappear_ttl = ttl
            msg.expires_at = msg.ts + ttl
        return msg

    def cleanup(self):
        now = int(time.time())
        return self.db.delete_expired_messages(now)

    async def loop(self, interval=10):
        while True:
            n = self.cleanup()
            await asyncio.sleep(interval)