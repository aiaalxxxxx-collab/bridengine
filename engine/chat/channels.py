"""engine/chat/channels.py - Dungeon 4: Broadcast Tower (Bosses 26-28)"""
from __future__ import annotations
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional

T_CHANCREATE = 85
T_CHANPOST = 86
T_CHANSUB = 87

@dataclass
class Channel:
    id: bytes
    name: str
    description: str = ''
    creator: bytes = b''
    created_at: float = field(default_factory=time.time)
    subscribers: set[bytes] = field(default_factory=set)

@dataclass
class ChannelPost:
    id: bytes
    channel_id: bytes
    data: bytes
    author: bytes
    ts: float = field(default_factory=time.time)
    views: list[bytes] = field(default_factory=list)
    comments_group: Optional[bytes] = None

class ChannelManager:
    def __init__(self):
        self._channels: dict[bytes, Channel] = {}
        self._posts: dict[bytes, ChannelPost] = {}

    # -- Boss 26: Channel Herald --
    def create_channel(self, name: str, creator: bytes, description: str = '') -> Channel:
        cid = hashlib.sha256(name.encode() + creator + str(time.time()).encode()).digest()[:16]
        ch = Channel(id=cid, name=name, description=description, creator=creator)
        ch.subscribers.add(creator)
        self._channels[cid] = ch
        return ch

    def subscribe(self, channel_id: bytes, uid: bytes) -> bool:
        ch = self._channels.get(channel_id)
        if not ch:
            return False
        ch.subscribers.add(uid)
        return True

    def unsubscribe(self, channel_id: bytes, uid: bytes) -> bool:
        ch = self._channels.get(channel_id)
        if not ch or uid == ch.creator:
            return False
        ch.subscribers.discard(uid)
        return True

    def get_subscribers(self, channel_id: bytes) -> set[bytes]:
        ch = self._channels.get(channel_id)
        return ch.subscribers if ch else set()

    def post(self, channel_id: bytes, author: bytes, data: bytes) -> Optional[ChannelPost]:
        ch = self._channels.get(channel_id)
        if not ch or author != ch.creator:
            return None
        pid = hashlib.sha256(data + str(time.time()).encode()).digest()[:16]
        p = ChannelPost(id=pid, channel_id=channel_id, data=data, author=author)
        self._posts[pid] = p
        return p

    def get_posts(self, channel_id: bytes) -> list[ChannelPost]:
        return [p for p in self._posts.values() if p.channel_id == channel_id]

    # -- Boss 27: Comment Thread --
    def link_discussion(self, post_id: bytes, group_id: bytes) -> bool:
        post = self._posts.get(post_id)
        if not post:
            return False
        post.comments_group = group_id
        return True

    def get_discussion(self, post_id: bytes) -> Optional[bytes]:
        post = self._posts.get(post_id)
        return post.comments_group if post else None

    # -- Boss 28: Channel Analytics --
    def record_view(self, post_id: bytes, viewer: bytes) -> int:
        post = self._posts.get(post_id)
        if not post:
            return 0
        if viewer not in post.views:
            post.views.append(viewer)
        return len(post.views)

    def get_view_count(self, post_id: bytes) -> int:
        post = self._posts.get(post_id)
        return len(post.views) if post else 0

    def get_analytics(self, channel_id: bytes) -> dict:
        posts = self.get_posts(channel_id)
        total_views = sum(len(p.views) for p in posts)
        return {
            'total_posts': len(posts),
            'total_views': total_views,
            'avg_views': total_views / len(posts) if posts else 0,
            'subscribers': len(self.get_subscribers(channel_id)),
        }
