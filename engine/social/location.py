"""BridEngine Location — live sharing, distance, nearby."""
import time, math, logging
from typing import Dict, Optional, Tuple

log = logging.getLogger("social.location")

def haversine(lat1, lon1, lat2, lon2) -> float:
    R = 6371000
    p = math.pi / 180
    a = (math.sin((lat2-lat1)*p/2)**2 +
         math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2)
    return R * 2 * math.asin(math.sqrt(a))

class LiveLocation:
    def __init__(self, uid: bytes, lat: float, lon: float, duration: int = 900):
        self.uid = uid
        self.lat = lat
        self.lon = lon
        self.duration = duration
        self.started = int(time.time())
        self.updated = self.started

    def update(self, lat: float, lon: float):
        self.lat = lat
        self.lon = lon
        self.updated = int(time.time())

    @property
    def expired(self) -> bool:
        return int(time.time()) - self.started > self.duration

    @property
    def remaining(self) -> int:
        return max(0, self.duration - (int(time.time()) - self.started))

class LocationManager:
    def __init__(self):
        self.live: Dict[bytes, LiveLocation] = {}

    def start_sharing(self, uid: bytes, lat: float, lon: float, duration: int = 900):
        self.live[uid] = LiveLocation(uid, lat, lon, duration)

    def update(self, uid: bytes, lat: float, lon: float):
        if uid in self.live:
            self.live[uid].update(lat, lon)

    def stop(self, uid: bytes):
        self.live.pop(uid, None)

    def get_nearby(self, lat: float, lon: float, radius_m: float = 1000):
        self._cleanup()
        return [
            loc for loc in self.live.values()
            if haversine(lat, lon, loc.lat, loc.lon) <= radius_m
        ]

    def distance_to(self, uid: bytes, lat: float, lon: float) -> Optional[float]:
        loc = self.live.get(uid)
        if loc:
            return haversine(lat, lon, loc.lat, loc.lon)
        return None

    def _cleanup(self):
        expired = [k for k, v in self.live.items() if v.expired]
        for k in expired:
            del self.live[k]
