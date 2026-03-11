"""BridEngine Stories — 24h TTL, viewers, reactions."""
import uuid, time, logging
from typing import Dict, List, Set

log = logging.getLogger("social.stories")

class Story:
    def __init__(self, uid: bytes, media: bytes, caption: str = ""):
        self.id = uuid.uuid4().bytes
        self.uid = uid
        self.media = media
        self.caption = caption
        self.ts = int(time.time())
        self.ttl = 86400
        self.viewers: Set[bytes] = set()
        self.reactions: Dict[bytes, str] = {}

    @property
    def expired(self) -> bool:
        return int(time.time()) - self.ts > self.ttl

    def view(self, uid: bytes):
        self.viewers.add(uid)

    def react(self, uid: bytes, emoji: str):
        self.reactions[uid] = emoji

class StoryManager:
    def __init__(self, db):
        self.db = db
        self.stories: Dict[bytes, List[Story]] = {}

    def post(self, uid: bytes, media: bytes, caption: str = "") -> Story:
        s = Story(uid, media, caption)
        self.stories.setdefault(uid, []).append(s)
        return s

    def get_feed(self, contacts: List[bytes]) -> List[Story]:
        self._cleanup()
        feed = []
        for uid in contacts:
            feed.extend(self.stories.get(uid, []))
        feed.sort(key=lambda s: s.ts, reverse=True)
        return feed

    def _cleanup(self):
        for uid in list(self.stories):
            self.stories[uid] = [s for s in self.stories[uid] if not s.expired]
            if not self.stories[uid]:
                del self.stories[uid]
