"""
BridEngine Feature #75 — Screen Share
Share screen during calls. Region capture. Annotations.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class ShareMode(Enum):
    FULLSCREEN = "fullscreen"
    WINDOW = "window"
    REGION = "region"

class ShareState(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"

@dataclass
class ScreenSession:
    session_id: str
    sharer: str
    mode: ShareMode
    state: ShareState = ShareState.ACTIVE
    viewers: set = field(default_factory=set)
    fps: int = 30
    resolution: str = "1080p"
    annotations: List[Dict] = field(default_factory=list)
    started: float = field(default_factory=time.time)
    frames_sent: int = 0

class ScreenShareManager:
    def __init__(self):
        self._sessions: Dict[str, ScreenSession] = {}
        self._counter = 0

    @property
    def session_count(self) -> int:
        return len(self._sessions)

    @property
    def active_count(self) -> int:
        return sum(1 for s in self._sessions.values() if s.state == ShareState.ACTIVE)

    def start(self, sharer: str, mode: ShareMode = ShareMode.FULLSCREEN,
              fps: int = 30, resolution: str = "1080p") -> ScreenSession:
        self._counter += 1
        sid = hashlib.sha256(f"ss:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        session = ScreenSession(session_id=sid, sharer=sharer, mode=mode, fps=fps, resolution=resolution)
        self._sessions[sid] = session
        return session

    def stop(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state != ShareState.STOPPED:
            s.state = ShareState.STOPPED
            return True
        return False

    def pause(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state == ShareState.ACTIVE:
            s.state = ShareState.PAUSED
            return True
        return False

    def resume(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state == ShareState.PAUSED:
            s.state = ShareState.ACTIVE
            return True
        return False

    def add_viewer(self, session_id: str, user_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state != ShareState.STOPPED:
            s.viewers.add(user_id)
            return True
        return False

    def remove_viewer(self, session_id: str, user_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and user_id in s.viewers:
            s.viewers.remove(user_id)
            return True
        return False

    def annotate(self, session_id: str, user_id: str, annotation: Dict) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state == ShareState.ACTIVE:
            s.annotations.append({"user": user_id, **annotation, "ts": time.time()})
            return True
        return False

    def send_frame(self, session_id: str) -> bool:
        s = self._sessions.get(session_id)
        if s and s.state == ShareState.ACTIVE:
            s.frames_sent += 1
            return True
        return False

    def get_session(self, session_id: str) -> Optional[ScreenSession]:
        return self._sessions.get(session_id)

    def viewer_count(self, session_id: str) -> int:
        s = self._sessions.get(session_id)
        return len(s.viewers) if s else 0

    def stats(self) -> dict:
        total_frames = sum(s.frames_sent for s in self._sessions.values())
        return {'sessions': self.session_count, 'active': self.active_count, 'frames': total_frames}
