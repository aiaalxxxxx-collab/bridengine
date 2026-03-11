"""BridEngine Scheduled Messages — send later, silent mode."""
import time, logging, heapq
from typing import List, Dict, Callable, Optional

log = logging.getLogger("social.scheduled")

class ScheduledMessage:
    def __init__(self, peer: bytes, text: str, send_at: int, silent: bool = False):
        self.peer = peer
        self.text = text
        self.send_at = send_at
        self.silent = silent
        self.sent = False

    def __lt__(self, other):
        return self.send_at < other.send_at

class Scheduler:
    def __init__(self, send_fn: Optional[Callable] = None):
        self._queue: List[ScheduledMessage] = []
        self._send = send_fn

    def schedule(self, peer: bytes, text: str, send_at: int, silent: bool = False):
        msg = ScheduledMessage(peer, text, send_at, silent)
        heapq.heappush(self._queue, msg)
        log.info(f"scheduled msg to {peer.hex()[:8]} at {send_at}")

    def tick(self):
        now = int(time.time())
        while self._queue and self._queue[0].send_at <= now:
            msg = heapq.heappop(self._queue)
            if not msg.sent and self._send:
                self._send(msg.peer, msg.text, silent=msg.silent)
                msg.sent = True

    def pending(self) -> List[Dict]:
        return [{"peer": m.peer, "text": m.text, "at": m.send_at}
                for m in self._queue if not m.sent]

    def cancel(self, peer: bytes, text: str) -> bool:
        for m in self._queue:
            if m.peer == peer and m.text == text and not m.sent:
                m.sent = True
                return True
        return False
