"""
BridEngine Feature #86 — Location-Based Groups
Groups tied to physical locations. Auto-join nearby.
"""
import time, hashlib, os, math
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class LocGroup:
    group_id: str
    name: str
    lat: float
    lon: float
    radius_m: float
    creator: str
    members: set = field(default_factory=set)
    messages: List[Dict] = field(default_factory=list)
    created: float = field(default_factory=time.time)

class LocationGroupManager:
    def __init__(self):
        self._groups: Dict[str, LocGroup] = {}
        self._counter = 0

    @property
    def group_count(self) -> int:
        return len(self._groups)

    @staticmethod
    def _distance(lat1, lon1, lat2, lon2) -> float:
        R = 6371000
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    def create(self, name: str, creator: str, lat: float, lon: float,
               radius_m: float = 500) -> LocGroup:
        self._counter += 1
        gid = hashlib.sha256(f"locg:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        group = LocGroup(group_id=gid, name=name, lat=lat, lon=lon,
                         radius_m=radius_m, creator=creator)
        group.members.add(creator)
        self._groups[gid] = group
        return group

    def join(self, group_id: str, user_id: str, lat: float, lon: float) -> bool:
        g = self._groups.get(group_id)
        if not g:
            return False
        dist = self._distance(lat, lon, g.lat, g.lon)
        if dist > g.radius_m:
            return False
        g.members.add(user_id)
        return True

    def leave(self, group_id: str, user_id: str) -> bool:
        g = self._groups.get(group_id)
        if g and user_id in g.members:
            g.members.discard(user_id)
            return True
        return False

    def send(self, group_id: str, user_id: str, text: str) -> bool:
        g = self._groups.get(group_id)
        if g and user_id in g.members:
            g.messages.append({"from": user_id, "text": text, "ts": time.time()})
            return True
        return False

    def discover_nearby(self, lat: float, lon: float) -> List[LocGroup]:
        nearby = []
        for g in self._groups.values():
            dist = self._distance(lat, lon, g.lat, g.lon)
            if dist <= g.radius_m:
                nearby.append(g)
        return nearby

    def get_group(self, group_id: str) -> Optional[LocGroup]:
        return self._groups.get(group_id)

    def get_messages(self, group_id: str, limit: int = 50) -> List[Dict]:
        g = self._groups.get(group_id)
        return g.messages[-limit:] if g else []

    def member_count(self, group_id: str) -> int:
        g = self._groups.get(group_id)
        return len(g.members) if g else 0

    def stats(self) -> dict:
        total_m = sum(len(g.members) for g in self._groups.values())
        return {'groups': self.group_count, 'members': total_m}
