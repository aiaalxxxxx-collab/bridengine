"""BridEngine #5: Burn After Reading 2.0.

Message deletes WHILE being read — based on reading speed, not timer.
Calculates words-per-minute, reveals text progressively, destroys behind.
"""
import time, hashlib, os
from typing import Optional, List
from dataclasses import dataclass, field


@dataclass
class BurnMessage:
    """A message that self-destructs based on reading progress."""
    msg_id: str
    text: str
    sender: bytes
    created: float
    words: List[str] = field(default_factory=list)
    wpm: int = 200             # assumed reading speed
    reveal_window: int = 5     # words visible at once
    current_pos: int = 0       # reader position
    started_at: float = 0      # when reading started
    burned: bool = False
    fully_read: bool = False


class BurnAfterReading:
    """Progressive burn: text appears and disappears as you read.

    Usage:
        burn = BurnAfterReading(sender_id)
        msg = burn.create("This message will self-destruct")
        # Reader starts:
        visible = burn.start_reading(msg.msg_id)
        # Every tick:
        visible = burn.tick(msg.msg_id)  # returns currently visible words
        # When done: message is gone forever
    """

    def __init__(self, sender_id: bytes):
        self._sender = sender_id
        self._messages = {}

    def create(self, text: str, wpm: int = 200,
               reveal_window: int = 5) -> BurnMessage:
        msg_id = os.urandom(16).hex()
        words = text.split()
        msg = BurnMessage(
            msg_id=msg_id,
            text=text,
            sender=self._sender,
            created=time.time(),
            words=words,
            wpm=wpm,
            reveal_window=reveal_window,
        )
        self._messages[msg_id] = msg
        return msg

    def start_reading(self, msg_id: str) -> Optional[str]:
        """Start reading — returns first visible chunk."""
        msg = self._messages.get(msg_id)
        if not msg or msg.burned:
            return None
        msg.started_at = time.time()
        msg.current_pos = 0
        return self._get_visible(msg)

    def tick(self, msg_id: str) -> Optional[str]:
        """Advance reading position based on elapsed time.
        Returns currently visible text, or None if fully burned.
        """
        msg = self._messages.get(msg_id)
        if not msg or msg.burned:
            return None
        if msg.started_at == 0:
            return self.start_reading(msg_id)

        elapsed = time.time() - msg.started_at
        words_read = int(elapsed * msg.wpm / 60)
        msg.current_pos = min(words_read, len(msg.words))

        if msg.current_pos >= len(msg.words):
            msg.fully_read = True
            msg.burned = True
            msg.text = ""
            msg.words = []
            return None

        return self._get_visible(msg)

    def force_burn(self, msg_id: str) -> bool:
        """Immediately destroy message."""
        msg = self._messages.get(msg_id)
        if not msg:
            return False
        msg.burned = True
        msg.text = ""
        msg.words = []
        return True

    def is_burned(self, msg_id: str) -> bool:
        msg = self._messages.get(msg_id)
        return msg.burned if msg else True

    def get_progress(self, msg_id: str) -> float:
        """Reading progress 0.0 to 1.0."""
        msg = self._messages.get(msg_id)
        if not msg or not msg.words:
            return 1.0
        total = len(msg.words) + msg.current_pos  # original count
        if total == 0:
            return 1.0
        return min(1.0, msg.current_pos / max(1, len(msg.words) + msg.current_pos - msg.reveal_window))

    @staticmethod
    def _get_visible(msg: BurnMessage) -> str:
        start = msg.current_pos
        end = min(start + msg.reveal_window, len(msg.words))
        if start >= len(msg.words):
            return ""
        return " ".join(msg.words[start:end])

    @property
    def active_count(self) -> int:
        return sum(1 for m in self._messages.values() if not m.burned)
