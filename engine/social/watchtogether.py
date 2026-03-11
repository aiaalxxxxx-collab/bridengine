"""
BridEngine Feature #73 — Watch Together
Sync video playback with friends. Shared controls.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class PlaybackState(Enum):
    PLAYING = "playing"
    PAUSED = "paused"
    STOPPED = "stopped"
    BUFFERING = "buffering"

@dataclass
class WatchSession:
    session_id: str
    host: str
    video_url: str
    state: PlaybackState = PlaybackState.STOPPED
    position_ms: int = 0
    viewers: Dict[str, float] = field(default_factory=dict)
    created: float = field(default_factory=time.time)
    chat: List[Dict] = field(default_factory=list)

class WatchTogether:
    def __init__(self):
        self._sessions: Dict[str, WatchSession] = {}
        self._counter = 0

    @property
    def session_count(self) -> int:
        return len(self._sessions)

    @property
    def active_count(self) -> int:
        return sum(1 for s in self._sessions.values() if s.state != PlaybackState.STOPPED)

    def create(self, host: str, video_url: str) -> WatchSession:
        self._counter += 1
        sid = hashlib.sha256(f"watch:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        session = WatchSession(session_id=sid, host=host, video_url=video_url)
        session.viewers[host] = time.time()
        self._sessions[sid] = session
        return session

    def join(self, session_id: str, user_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s:
            s.viewers[user_id] = time.time()
            return True
        return False

    def leave(self, session_id: str, user_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and user_id in s.viewers and user_id != s.host:
            del s.viewers[user_id]
            return True
        return False

    def play(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s:
            s.state = PlaybackState.PLAYING
            return True
        return False

    def pause(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s:
            s.state = PlaybackState.PAUSED
            return True
        return False

    def seek(self, session_id: str, position_ms: int) -> bool:
        s = self._sessions.get(session_id)
        if s and position_ms >= 0:
            s.position_ms = position_ms
            return True
        return False

    def send_chat(self, session_id: str, user_id: str, text: str) -> bool:
        s = self._sessions.get(session_id)
        if s and user_id in s.viewers:
            s.chat.append({"user": user_id, "text": text, "ts": time.time()})
            return True
        return False

    def get_session(self, session_id: str) -> Optional[WatchSession]:
        return self._sessions.get(session_id)

    def get_chat(self, session_id: str, limit: int = 50) -> List[Dict]:
        s = self._sessions.get(session_id)
        return s.chat[-limit:] if s else []

    def viewer_count(self, session_id: str) -> int:
        s = self._sessions.get(session_id)
        return len(s.viewers) if s else 0

    def end(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s:
            s.state = PlaybackState.STOPPED
            return True
        return False

    def stats(self) -> dict:
        viewers = sum(len(s.viewers) for s in self._sessions.values() if s.state != PlaybackState.STOPPED)
        return {'sessions': self.session_count, 'active': self.active_count, 'viewers': viewers}
