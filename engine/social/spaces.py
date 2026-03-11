"""
BridEngine Feature #72 — Spaces (Audio Rooms)
Twitter Spaces-like audio rooms. Live listeners, speakers, hand-raise.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class SpaceRole(Enum):
    HOST = "host"
    SPEAKER = "speaker"
    LISTENER = "listener"

class SpaceState(Enum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    ENDED = "ended"

@dataclass
class SpaceParticipant:
    user_id: str
    role: SpaceRole
    joined_at: float = field(default_factory=time.time)
    muted: bool = True
    hand_raised: bool = False

@dataclass
class Space:
    space_id: str
    title: str
    host: str
    state: SpaceState = SpaceState.SCHEDULED
    participants: Dict[str, SpaceParticipant] = field(default_factory=dict)
    created: float = field(default_factory=time.time)
    started_at: float = 0.0
    ended_at: float = 0.0
    max_speakers: int = 10
    recording: bool = False

class SpacesManager:
    def __init__(self):
        self._spaces: Dict[str, Space] = {}
        self._counter = 0

    @property
    def space_count(self) -> int:
        return len(self._spaces)

    @property
    def live_count(self) -> int:
        return sum(1 for s in self._spaces.values() if s.state == SpaceState.LIVE)

    def create(self, title: str, host: str, max_speakers: int = 10) -> Space:
        self._counter += 1
        sid = hashlib.sha256(f"space:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        space = Space(space_id=sid, title=title, host=host, max_speakers=max_speakers)
        space.participants[host] = SpaceParticipant(host, SpaceRole.HOST, muted=False)
        self._spaces[sid] = space
        return space

    def start(self, space_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and s.state == SpaceState.SCHEDULED:
            s.state = SpaceState.LIVE
            s.started_at = time.time()
            return True
        return False

    def end(self, space_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and s.state == SpaceState.LIVE:
            s.state = SpaceState.ENDED
            s.ended_at = time.time()
            return True
        return False

    def join(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if not s or s.state != SpaceState.LIVE:
            return False
        if user_id not in s.participants:
            s.participants[user_id] = SpaceParticipant(user_id, SpaceRole.LISTENER)
        return True

    def leave(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and user_id in s.participants and user_id != s.host:
            del s.participants[user_id]
            return True
        return False

    def raise_hand(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and user_id in s.participants:
            s.participants[user_id].hand_raised = True
            return True
        return False

    def promote_speaker(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if not s or user_id not in s.participants:
            return False
        speakers = sum(1 for p in s.participants.values() if p.role == SpaceRole.SPEAKER)
        if speakers >= s.max_speakers:
            return False
        s.participants[user_id].role = SpaceRole.SPEAKER
        s.participants[user_id].muted = False
        s.participants[user_id].hand_raised = False
        return True

    def demote_listener(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and user_id in s.participants:
            s.participants[user_id].role = SpaceRole.LISTENER
            s.participants[user_id].muted = True
            return True
        return False

    def mute(self, space_id: str, user_id: str) -> bool:
        s = self._spaces.get(space_id)
        if s and user_id in s.participants:
            s.participants[user_id].muted = True
            return True
        return False

    def get_space(self, space_id: str) -> Optional[Space]:
        return self._spaces.get(space_id)

    def get_participants(self, space_id: str) -> List[SpaceParticipant]:
        s = self._spaces.get(space_id)
        return list(s.participants.values()) if s else []

    def get_raised_hands(self, space_id: str) -> List[str]:
        s = self._spaces.get(space_id)
        if not s: return []
        return [uid for uid, p in s.participants.items() if p.hand_raised]

    def list_live(self) -> List[Space]:
        return [s for s in self._spaces.values() if s.state == SpaceState.LIVE]

    def stats(self) -> dict:
        total_p = sum(len(s.participants) for s in self._spaces.values() if s.state == SpaceState.LIVE)
        return {'spaces': self.space_count, 'live': self.live_count, 'participants': total_p}
