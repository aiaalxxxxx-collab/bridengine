"""Boss 50: PUSH GATEWAY."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

class PushPriority(Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"

@dataclass
class PushToken:
    user_id: int
    token: str
    platform: str = "android"  # android, ios, web
    created: float = field(default_factory=time.time)
    is_active: bool = True

@dataclass
class PushNotification:
    recipient_id: int
    title: str
    body: str
    priority: PushPriority = PushPriority.NORMAL
    data: Dict = field(default_factory=dict)
    sent: bool = False
    timestamp: float = field(default_factory=time.time)

class PushGateway:
    def __init__(self):
        self._tokens: Dict[int, List[PushToken]] = {}
        self._queue: List[PushNotification] = []
        self._sent: List[PushNotification] = []

    def register_token(self, user_id: int, token: str, platform: str = "android") -> PushToken:
        pt = PushToken(user_id=user_id, token=token, platform=platform)
        self._tokens.setdefault(user_id, []).append(pt)
        return pt

    def push(self, user_id: int, title: str, body: str,
             priority: PushPriority = PushPriority.NORMAL, **data) -> PushNotification:
        notif = PushNotification(recipient_id=user_id, title=title, body=body,
                                  priority=priority, data=data)
        self._queue.append(notif)
        return notif

    def flush(self) -> int:
        count = 0
        for notif in self._queue:
            tokens = self._tokens.get(notif.recipient_id, [])
            if tokens:
                notif.sent = True
                self._sent.append(notif)
                count += 1
        self._queue.clear()
        return count

    @property
    def queued(self) -> int:
        return len(self._queue)

    @property
    def sent_count(self) -> int:
        return len(self._sent)

    def get_tokens(self, user_id: int) -> List[PushToken]:
        return self._tokens.get(user_id, [])
