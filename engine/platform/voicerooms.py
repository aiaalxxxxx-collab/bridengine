"""
BridEngine Feature #82 — Voice Rooms (Always-On)
Discord-style voice channels. Drop in, drop out.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class VoiceState(Enum):
    CONNECTED = "connected"
    MUTED = "muted"
    DEAFENED = "deafened"

@dataclass
class VoiceUser:
    user_id: str
    state: VoiceState = VoiceState.CONNECTED
    joined_at: float = field(default_factory=time.time)
    speaking: bool = False

@dataclass
class VoiceRoom:
    room_id: str
    name: str
    group_id: str
    users: Dict[str, VoiceUser] = field(default_factory=dict)
    max_users: int = 50
    created: float = field(default_factory=time.time)
    persistent: bool = True

class VoiceRoomManager:
    def __init__(self):
        self._rooms: Dict[str, VoiceRoom] = {}
        self._counter = 0

    @property
    def room_count(self) -> int:
        return len(self._rooms)

    def create(self, name: str, group_id: str, max_users: int = 50) -> VoiceRoom:
        self._counter += 1
        rid = hashlib.sha256(f"vr:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        room = VoiceRoom(room_id=rid, name=name, group_id=group_id, max_users=max_users)
        self._rooms[rid] = room
        return room

    def join(self, room_id: str, user_id: str) -> bool:
        r = self._rooms.get(room_id)
        if not r or len(r.users) >= r.max_users:
            return False
        if user_id in r.users:
            return False
        r.users[user_id] = VoiceUser(user_id=user_id)
        return True

    def leave(self, room_id: str, user_id: str) -> bool:
        r = self._rooms.get(room_id)
        if r and user_id in r.users:
            del r.users[user_id]
            return True
        return False

    def mute(self, room_id: str, user_id: str) -> bool:
        r = self._rooms.get(room_id)
        if r and user_id in r.users:
            r.users[user_id].state = VoiceState.MUTED
            return True
        return False

    def unmute(self, room_id: str, user_id: str) -> bool:
        r = self._rooms.get(room_id)
        if r and user_id in r.users:
            r.users[user_id].state = VoiceState.CONNECTED
            return True
        return False

    def deafen(self, room_id: str, user_id: str) -> bool:
        r = self._rooms.get(room_id)
        if r and user_id in r.users:
            r.users[user_id].state = VoiceState.DEAFENED
            return True
        return False

    def set_speaking(self, room_id: str, user_id: str, speaking: bool) -> bool:
        r = self._rooms.get(room_id)
        if r and user_id in r.users:
            r.users[user_id].speaking = speaking
            return True
        return False

    def get_room(self, room_id: str) -> Optional[VoiceRoom]:
        return self._rooms.get(room_id)

    def get_group_rooms(self, group_id: str) -> List[VoiceRoom]:
        return [r for r in self._rooms.values() if r.group_id == group_id]

    def get_user_count(self, room_id: str) -> int:
        r = self._rooms.get(room_id)
        return len(r.users) if r else 0

    def delete(self, room_id: str) -> bool:
        if room_id in self._rooms:
            del self._rooms[room_id]
            return True
        return False

    def stats(self) -> dict:
        total_u = sum(len(r.users) for r in self._rooms.values())
        return {'rooms': self.room_count, 'connected': total_u}
