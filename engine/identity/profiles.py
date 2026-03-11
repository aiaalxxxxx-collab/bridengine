"""BridEngine Profiles — avatar, bio, emoji status, dynamic identity."""
import time, logging
from typing import Optional, Dict

log = logging.getLogger("identity.profiles")

class EmojiStatus:
    def __init__(self, emoji: str, expires: int = 0):
        self.emoji = emoji
        self.set_at = int(time.time())
        self.expires = expires

    @property
    def active(self) -> bool:
        if self.expires == 0:
            return True
        return int(time.time()) < self.expires

class Profile:
    def __init__(self, uid: bytes, name: str):
        self.uid = uid
        self.name = name
        self.bio: str = ""
        self.avatar: Optional[bytes] = None
        self.avatar_video: Optional[bytes] = None
        self.birthday: str = ""
        self.emoji_status: Optional[EmojiStatus] = None
        self.note: str = ""
        self.custom_wallpaper: str = ""

    def set_emoji_status(self, emoji: str, duration_h: int = 0):
        exp = int(time.time()) + duration_h * 3600 if duration_h else 0
        self.emoji_status = EmojiStatus(emoji, exp)

    def get_display_name(self) -> str:
        es = ""
        if self.emoji_status and self.emoji_status.active:
            es = f" {self.emoji_status.emoji}"
        return f"{self.name}{es}"

class ProfileManager:
    def __init__(self, db):
        self.db = db
        self.profiles: Dict[bytes, Profile] = {}

    def get_or_create(self, uid: bytes, name: str = "Unknown") -> Profile:
        if uid not in self.profiles:
            self.profiles[uid] = Profile(uid, name)
        return self.profiles[uid]

    def update(self, uid: bytes, **kw):
        p = self.get_or_create(uid)
        for k, v in kw.items():
            if hasattr(p, k):
                setattr(p, k, v)
