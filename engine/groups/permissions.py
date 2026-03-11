""""Group Permissions — granular flags + anti-spam + slow mode."""

class Permissions:
    CAN_MSG = 1
    CAN_MEDIA = 2
    CAN_STICKER = 4
    CAN_LINK = 8
    CAN_INVITE = 16
    ALL = CAN_MSG | CAN_MEDIA | CAN_STICKER | CAN_LINK | CAN_INVITE

    @staticmethod
    def check(member_perms, required):
        return (member_perms & required) == required


class AntiSpam:
    def __init__(self):
        self.rate_limit = 30  # msgs per minute
        self._counters = {}

    def check(self, user_id) -> bool:
        import time
        now = time.time()
        if user_id not in self._counters:
            self._counters[user_id] = []
        self._counters[user_id] = [t for t in self._counters[user_id] if now - t < 60]
        if len(self._counters[user_id]) >= self.rate_limit:
            return False
        self._counters[user_id].append(now)
        return True

    def url_filter(self, text):
        import re
        return not bool(re.search(r'https?://', text))


class SlowMode:
    OPTIONS = {"off": 0, "30s": 30, "1m": 60, "5m": 300, "15m": 900}

    def __init__(self, interval=0):
        self.interval = interval
        self._last_msg = {}

    def can_send(self, user_id) -> bool:
        if self.interval == 0:
            return True
        import time
        last = self._last_msg.get(user_id, 0)
        if time.time() - last < self.interval:
            return False
        self._last_msg[user_id] = time.time()
        return True
