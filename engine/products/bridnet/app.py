"""DUNGEON 9: PRODUCT ASSEMBLY - Boss 37: BRIDNET ASSEMBLY."""

import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum


class AppMode(Enum):
    MESSENGER = "messenger"
    BROWSER = "browser"
    BOTH = "both"


class ChatType(Enum):
    PRIVATE = "private"
    GROUP = "group"
    CHANNEL = "channel"
    BOT = "bot"


class ActivityStatus(Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    RECENTLY = "recently"
    AWAY = "away"
    DND = "dnd"  # do not disturb


@dataclass
class ChatItem:
    """Sidebar chat list item."""
    chat_id: int
    title: str
    chat_type: ChatType = ChatType.PRIVATE
    last_message: str = ""
    timestamp: float = field(default_factory=time.time)
    unread_count: int = 0
    is_pinned: bool = False
    is_muted: bool = False
    avatar_url: str = ""

    @property
    def has_unread(self) -> bool:
        return self.unread_count > 0

    @property
    def preview(self) -> str:
        if len(self.last_message) > 50:
            return self.last_message[:47] + "..."
        return self.last_message


@dataclass 
class ChatBubble:
    """Message bubble in chat view."""
    message_id: int
    sender_id: int
    sender_name: str
    text: str
    timestamp: float = field(default_factory=time.time)
    is_outgoing: bool = False
    is_read: bool = False
    reply_to: Optional[int] = None
    is_edited: bool = False

    @property
    def time_str(self) -> str:
        t = time.localtime(self.timestamp)
        return f"{t.tm_hour:02d}:{t.tm_min:02d}"

    @property
    def status_icon(self) -> str:
        if not self.is_outgoing:
            return ""
        return "✓✓" if self.is_read else "✓"


@dataclass
class InputBar:
    """Chat input bar state."""
    text: str = ""
    reply_to: Optional[int] = None
    is_recording_voice: bool = False
    attachments: List[str] = field(default_factory=list)

    def set_text(self, text: str):
        self.text = text

    def add_attachment(self, path: str):
        self.attachments.append(path)

    def clear(self):
        self.text = ""
        self.reply_to = None
        self.attachments.clear()

    @property
    def has_content(self) -> bool:
        return bool(self.text.strip()) or bool(self.attachments)

    @property
    def can_send(self) -> bool:
        return self.has_content and not self.is_recording_voice


@dataclass
class MeshDashboard:
    """Mesh network status dashboard."""
    peer_count: int = 0
    active_transports: List[str] = field(default_factory=list)
    bytes_sent: int = 0
    bytes_received: int = 0
    uptime_seconds: float = 0.0

    @property
    def is_connected(self) -> bool:
        return self.peer_count > 0

    @property
    def transport_summary(self) -> str:
        if not self.active_transports:
            return "No transports"
        return ", ".join(self.active_transports)

    def add_transport(self, name: str):
        if name not in self.active_transports:
            self.active_transports.append(name)


@dataclass
class AppSettings:
    """BridNet app settings."""
    theme: str = "dark"
    language: str = "en"
    notifications_enabled: bool = True
    auto_download_media: bool = True
    mesh_enabled: bool = True
    ai_enabled: bool = True
    font_size: int = 14
    bubble_style: str = "rounded"

    def to_dict(self) -> dict:
        return {
            "theme": self.theme,
            "language": self.language,
            "notifications": self.notifications_enabled,
            "auto_download": self.auto_download_media,
            "mesh": self.mesh_enabled,
            "ai": self.ai_enabled,
            "font_size": self.font_size,
            "bubble_style": self.bubble_style,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AppSettings":
        return cls(
            theme=d.get("theme", "dark"),
            language=d.get("language", "en"),
            notifications_enabled=d.get("notifications", True),
            auto_download_media=d.get("auto_download", True),
            mesh_enabled=d.get("mesh", True),
            ai_enabled=d.get("ai", True),
            font_size=d.get("font_size", 14),
            bubble_style=d.get("bubble_style", "rounded"),
        )


class Sidebar:
    """Chat sidebar with chat list management."""

    def __init__(self):
        self._chats: Dict[int, ChatItem] = {}
        self._selected_id: Optional[int] = None

    def add_chat(self, chat: ChatItem):
        self._chats[chat.chat_id] = chat

    def remove_chat(self, chat_id: int):
        self._chats.pop(chat_id, None)
        if self._selected_id == chat_id:
            self._selected_id = None

    def select(self, chat_id: int):
        if chat_id in self._chats:
            self._selected_id = chat_id

    @property
    def selected(self) -> Optional[ChatItem]:
        if self._selected_id is not None:
            return self._chats.get(self._selected_id)
        return None

    @property
    def chat_count(self) -> int:
        return len(self._chats)

    def get_sorted_chats(self) -> List[ChatItem]:
        chats = list(self._chats.values())
        pinned = [c for c in chats if c.is_pinned]
        normal = [c for c in chats if not c.is_pinned]
        pinned.sort(key=lambda c: c.timestamp, reverse=True)
        normal.sort(key=lambda c: c.timestamp, reverse=True)
        return pinned + normal

    @property
    def total_unread(self) -> int:
        return sum(c.unread_count for c in self._chats.values())


class ChatView:
    """Chat message view."""

    def __init__(self):
        self._bubbles: List[ChatBubble] = []
        self._scroll_position: int = 0

    def add_bubble(self, bubble: ChatBubble):
        self._bubbles.append(bubble)

    @property
    def bubble_count(self) -> int:
        return len(self._bubbles)

    def get_bubbles(self, limit: int = 50) -> List[ChatBubble]:
        return self._bubbles[-limit:]

    def clear(self):
        self._bubbles.clear()
        self._scroll_position = 0

    def scroll_to_bottom(self):
        self._scroll_position = max(0, len(self._bubbles) - 1)

    @property
    def last_bubble(self) -> Optional[ChatBubble]:
        return self._bubbles[-1] if self._bubbles else None


class BridNetApp:
    """BridNet Messenger Application."""

    VERSION = "2.0.0"
    APP_NAME = "BridNet"

    def __init__(self, settings: Optional[AppSettings] = None):
        self.settings = settings or AppSettings()
        self.sidebar = Sidebar()
        self.chat_view = ChatView()
        self.input_bar = InputBar()
        self.mesh = MeshDashboard()
        self._running = False
        self._user_id: Optional[int] = None
        self._activity = ActivityStatus.OFFLINE

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def activity_status(self) -> ActivityStatus:
        return self._activity

    def set_activity(self, status: ActivityStatus):
        self._activity = status

    def start(self, user_id: int):
        self._user_id = user_id
        self._running = True
        self._activity = ActivityStatus.ONLINE

    def stop(self):
        self._running = False
        self._activity = ActivityStatus.OFFLINE

    def open_chat(self, chat_id: int):
        self.sidebar.select(chat_id)
        self.chat_view.clear()

    def send_message(self, text: str) -> Optional[ChatBubble]:
        if not text.strip():
            return None
        bubble = ChatBubble(
            message_id=self.chat_view.bubble_count + 1,
            sender_id=self._user_id or 0,
            sender_name="Me",
            text=text,
            is_outgoing=True,
        )
        self.chat_view.add_bubble(bubble)
        self.input_bar.clear()
        return bubble

    @property
    def version_info(self) -> str:
        return f"{self.APP_NAME} v{self.VERSION}"
