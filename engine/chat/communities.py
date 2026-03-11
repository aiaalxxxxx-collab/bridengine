"""engine/chat/communities.py - Dungeon 4: Broadcast Tower (Bosses 29-31)"""
from __future__ import annotations
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional
from enum import IntEnum

T_COMMUNITYCREATE = 100
T_COMMUNITYINVITE = 101
T_COMMUNITYANNOUNCE = 102
T_COMMUNITYEVENT = 103

MAX_GROUPS = 100

class RSVPStatus(IntEnum):
    GOING = 1
    MAYBE = 2
    NOT_GOING = 3

@dataclass
class Community:
    id: bytes
    name: str
    description: str = ''
    creator: bytes = b''
    created_at: float = field(default_factory=time.time)
    members: set[bytes] = field(default_factory=set)
    groups: list[bytes] = field(default_factory=list)
    announce_group: Optional[bytes] = None

@dataclass
class CommunityEvent:
    id: bytes
    community_id: bytes
    title: str
    date: str
    location: str = ''
    creator: bytes = b''
    rsvps: dict[bytes, RSVPStatus] = field(default_factory=dict)

class CommunityManager:
    def __init__(self):
        self._communities: dict[bytes, Community] = {}
        self._events: dict[bytes, CommunityEvent] = {}

    # -- Boss 29: Community Emperor --
    def create_community(self, name: str, creator: bytes, description: str = '') -> Community:
        cid = hashlib.sha256(name.encode() + creator + str(time.time()).encode()).digest()[:16]
        c = Community(id=cid, name=name, description=description, creator=creator)
        c.members.add(creator)
        self._communities[cid] = c
        return c

    def add_member(self, community_id: bytes, uid: bytes) -> bool:
        c = self._communities.get(community_id)
        if not c:
            return False
        c.members.add(uid)
        return True

    def remove_member(self, community_id: bytes, uid: bytes) -> bool:
        c = self._communities.get(community_id)
        if not c or uid == c.creator:
            return False
        c.members.discard(uid)
        return True

    def add_group(self, community_id: bytes, group_id: bytes) -> bool:
        c = self._communities.get(community_id)
        if not c:
            return False
        if len(c.groups) >= MAX_GROUPS:
            return False
        if group_id not in c.groups:
            c.groups.append(group_id)
        return True

    def get_groups(self, community_id: bytes) -> list[bytes]:
        c = self._communities.get(community_id)
        return list(c.groups) if c else []

    # -- Boss 30: Announcement Horn --
    def set_announce_group(self, community_id: bytes, group_id: bytes) -> bool:
        c = self._communities.get(community_id)
        if not c:
            return False
        c.announce_group = group_id
        return True

    def get_announce_group(self, community_id: bytes) -> Optional[bytes]:
        c = self._communities.get(community_id)
        return c.announce_group if c else None

    def is_announce_group(self, community_id: bytes, group_id: bytes) -> bool:
        c = self._communities.get(community_id)
        return c.announce_group == group_id if c else False

    # -- Boss 31: Event Planner --
    def create_event(self, community_id: bytes, title: str, date: str,
                     location: str = '', creator: bytes = b'') -> Optional[CommunityEvent]:
        c = self._communities.get(community_id)
        if not c:
            return None
        eid = hashlib.sha256(title.encode() + date.encode() + str(time.time()).encode()).digest()[:16]
        ev = CommunityEvent(id=eid, community_id=community_id, title=title,
                            date=date, location=location, creator=creator)
        self._events[eid] = ev
        return ev

    def rsvp(self, event_id: bytes, uid: bytes, status: RSVPStatus) -> bool:
        ev = self._events.get(event_id)
        if not ev:
            return False
        ev.rsvps[uid] = status
        return True

    def get_rsvps(self, event_id: bytes) -> dict[bytes, RSVPStatus]:
        ev = self._events.get(event_id)
        return dict(ev.rsvps) if ev else {}

    def get_events(self, community_id: bytes) -> list[CommunityEvent]:
        return [e for e in self._events.values() if e.community_id == community_id]
