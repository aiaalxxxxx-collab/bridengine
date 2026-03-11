"""BridEngine Chat Folders — organize, pin, archive, share."""
import uuid, time, logging
from typing import Dict, List, Set

log = logging.getLogger("groups.folders")

class Folder:
    def __init__(self, name: str, icon: str = "📁"):
        self.id = uuid.uuid4().bytes
        self.name = name
        self.icon = icon
        self.chats: Set[bytes] = set()
        self.pinned: Set[bytes] = set()
        self.archived: Set[bytes] = set()
        self.muted: Set[bytes] = set()
        self.share_link: str = ""

    def add_chat(self, chat_id: bytes):
        self.chats.add(chat_id)

    def remove_chat(self, chat_id: bytes):
        self.chats.discard(chat_id)
        self.pinned.discard(chat_id)

    def pin(self, chat_id: bytes):
        self.pinned.add(chat_id)

    def unpin(self, chat_id: bytes):
        self.pinned.discard(chat_id)

    def archive(self, chat_id: bytes):
        self.archived.add(chat_id)

    def mute(self, chat_id: bytes):
        self.muted.add(chat_id)

    def create_share_link(self) -> str:
        import hashlib
        h = hashlib.sha256(self.id + str(time.time()).encode()).hexdigest()[:12]
        self.share_link = f"bridnet://folder/{h}"
        return self.share_link

DEFAULT_FOLDERS = [
    ("All", "💬"), ("Personal", "👤"), ("Work", "💼"),
    ("Channels", "📣"), ("Bots", "🤖"),
]

class FolderManager:
    def __init__(self, db):
        self.db = db
        self.folders: Dict[bytes, Folder] = {}
        for name, icon in DEFAULT_FOLDERS:
            f = Folder(name, icon)
            self.folders[f.id] = f

    def create(self, name: str, icon: str = "📁") -> Folder:
        f = Folder(name, icon)
        self.folders[f.id] = f
        return f
