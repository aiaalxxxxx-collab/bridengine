"""Boss 52: CHANNEL BROADCAST."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Set

@dataclass
class BroadcastPost:
    post_id: int
    channel_id: int
    content: str
    view_count: int = 0
    timestamp: float = field(default_factory=time.time)

class BroadcastSystem:
    def __init__(self):
        self._channels: Dict[int, Set[int]] = {}  # channel_id -> subscriber_ids
        self._posts: List[BroadcastPost] = []
        self._delivery_log: Dict[int, List[int]] = {}

    def create_channel(self, channel_id: int):
        self._channels[channel_id] = set()

    def subscribe(self, channel_id: int, user_id: int):
        self._channels.setdefault(channel_id, set()).add(user_id)

    def unsubscribe(self, channel_id: int, user_id: int):
        if channel_id in self._channels:
            self._channels[channel_id].discard(user_id)

    def subscriber_count(self, channel_id: int) -> int:
        return len(self._channels.get(channel_id, set()))

    def post(self, channel_id: int, content: str) -> BroadcastPost:
        p = BroadcastPost(post_id=len(self._posts)+1, channel_id=channel_id, content=content)
        self._posts.append(p)
        subs = self._channels.get(channel_id, set())
        self._delivery_log[p.post_id] = list(subs)
        p.view_count = len(subs)
        return p

    def fan_out(self, post_id: int) -> List[int]:
        return self._delivery_log.get(post_id, [])

    @property
    def total_posts(self) -> int:
        return len(self._posts)
