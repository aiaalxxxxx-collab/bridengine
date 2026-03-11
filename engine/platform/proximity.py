"""
BridEngine Feature #83 — Proximity Chat
Auto-chat with nearby people. Concerts, conferences, events.
"""
import time, hashlib, os, math
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

@dataclass
class ProximityUser:
    user_id: str
    lat: float
    lon: float
    nickname: str = ""
    visible: bool = True
    last_ping: float = field(default_factory=time.time)

class ProximityChat:
    def __init__(self, radius_m: float = 100.0):
        self._users: Dict[str, ProximityUser] = {}
        self._radius = radius_m
        self._messages: List[Dict] = []

    @property
    def user_count(self) -> int:
        return len(self._users)

    def register(self, user_id: str, lat: float, lon: float, nickname: str = "") -> ProximityUser:
        u = ProximityUser(user_id=user_id, lat=lat, lon=lon, nickname=nickname or user_id)
        self._users[user_id] = u
        return u

    def update_location(self, user_id: str, lat: float, lon: float) -> bool:
        u = self._users.get(user_id)
        if u:
            u.lat = lat; u.lon = lon; u.last_ping = time.time()
            return True
        return False

    def set_visible(self, user_id: str, visible: bool) -> bool:
        u = self._users.get(user_id)
        if u:
            u.visible = visible
            return True
        return False

    @staticmethod
    def _distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371000
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    def get_nearby(self, user_id: str) -> List[ProximityUser]:
        u = self._users.get(user_id)
        if not u:
            return []
        nearby = []
        for other in self._users.values():
            if other.user_id == user_id or not other.visible:
                continue
            dist = self._distance(u.lat, u.lon, other.lat, other.lon)
            if dist <= self._radius:
                nearby.append(other)
        return nearby

    def send_message(self, user_id: str, text: str) -> int:
        u = self._users.get(user_id)
        if not u:
            return 0
        nearby = self.get_nearby(user_id)
        msg = {"from": user_id, "text": text, "ts": time.time(),
               "recipients": [n.user_id for n in nearby]}
        self._messages.append(msg)
        return len(nearby)

    def get_messages(self, user_id: str, limit: int = 50) -> List[Dict]:
        msgs = [m for m in self._messages
                if m["from"] == user_id or user_id in m.get("recipients", [])]
        return msgs[-limit:]

    def remove(self, user_id: str) -> bool:
        if user_id in self._users:
            del self._users[user_id]
            return True
        return False

    def set_radius(self, radius_m: float):
        self._radius = radius_m

    def stats(self) -> dict:
        return {'users': self.user_count, 'messages': len(self._messages), 'radius': self._radius}
