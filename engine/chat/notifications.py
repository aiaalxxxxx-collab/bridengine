"""
BridEngine Feature #39 — Smart Notifications
Priority-based notifications. DND mode. Per-chat settings.
"""
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import Enum

class NotifPriority(Enum):
    SILENT = 0
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

class NotifType(Enum):
    MESSAGE = "message"
    CALL = "call"
    GROUP = "group"
    MENTION = "mention"
    SYSTEM = "system"
    EMERGENCY = "emergency"

@dataclass
class Notification:
    notif_id: str
    notif_type: NotifType
    priority: NotifPriority
    title: str
    body: str
    chat_id: str = ""
    sender: str = ""
    timestamp: float = field(default_factory=time.time)
    read: bool = False
    dismissed: bool = False

class NotificationManager:
    def __init__(self):
        self._notifications: List[Notification] = []
        self._dnd = False
        self._dnd_until: float = 0.0
        self._chat_settings: Dict[str, NotifPriority] = {}
        self._callbacks: List[Callable] = []
        self._max_stored = 1000
        self._counter = 0

    @property
    def unread_count(self) -> int:
        return sum(1 for n in self._notifications if not n.read and not n.dismissed)

    @property
    def is_dnd(self) -> bool:
        if self._dnd_until > 0 and time.time() > self._dnd_until:
            self._dnd = False
            self._dnd_until = 0
        return self._dnd

    @property
    def total_count(self) -> int:
        return len(self._notifications)

    def on_notification(self, cb: Callable):
        self._callbacks.append(cb)

    def notify(self, notif_type: NotifType, title: str, body: str,
               priority: NotifPriority = NotifPriority.NORMAL,
               chat_id: str = "", sender: str = "") -> Optional[Notification]:
        # Check DND
        if self.is_dnd and priority.value < NotifPriority.URGENT.value:
            return None
        # Check per-chat mute
        chat_prio = self._chat_settings.get(chat_id)
        if chat_prio and priority.value < chat_prio.value:
            return None
        self._counter += 1
        notif = Notification(
            notif_id=f"n_{self._counter}", notif_type=notif_type,
            priority=priority, title=title, body=body,
            chat_id=chat_id, sender=sender,
        )
        self._notifications.append(notif)
        if len(self._notifications) > self._max_stored:
            self._notifications = self._notifications[-self._max_stored//2:]
        for cb in self._callbacks:
            cb(notif)
        return notif

    def mark_read(self, notif_id: str) -> bool:
        for n in self._notifications:
            if n.notif_id == notif_id:
                n.read = True
                return True
        return False

    def mark_all_read(self) -> int:
        count = 0
        for n in self._notifications:
            if not n.read:
                n.read = True
                count += 1
        return count

    def dismiss(self, notif_id: str) -> bool:
        for n in self._notifications:
            if n.notif_id == notif_id:
                n.dismissed = True
                return True
        return False

    def enable_dnd(self, duration_minutes: float = 0):
        self._dnd = True
        if duration_minutes > 0:
            self._dnd_until = time.time() + duration_minutes * 60

    def disable_dnd(self):
        self._dnd = False
        self._dnd_until = 0

    def mute_chat(self, chat_id: str, min_priority: NotifPriority = NotifPriority.HIGH):
        self._chat_settings[chat_id] = min_priority

    def unmute_chat(self, chat_id: str):
        self._chat_settings.pop(chat_id, None)

    def get_unread(self) -> List[Notification]:
        return [n for n in self._notifications if not n.read and not n.dismissed]

    def get_by_type(self, notif_type: NotifType) -> List[Notification]:
        return [n for n in self._notifications if n.notif_type == notif_type]

    def clear_all(self):
        self._notifications.clear()
        self._counter = 0
