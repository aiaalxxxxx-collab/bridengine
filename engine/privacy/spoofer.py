"""
BridEngine Feature #13 — Location Spoofer
Send fake geolocation without external apps.
"""
import time, math, random, os
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum

class SpoofMode(Enum):
    STATIC = "static"
    ROUTE = "route"
    RANDOM_WALK = "random_walk"
    CIRCLE = "circle"

@dataclass
class GeoPoint:
    lat: float
    lon: float
    alt: float = 0.0
    accuracy: float = 10.0
    timestamp: float = field(default_factory=time.time)

    def distance_to(self, other: 'GeoPoint') -> float:
        R = 6371000
        la1, la2 = math.radians(self.lat), math.radians(other.lat)
        dla = math.radians(other.lat - self.lat)
        dlo = math.radians(other.lon - self.lon)
        a = math.sin(dla/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dlo/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

class LocationSpoofer:
    CITIES = {
        'moscow': GeoPoint(55.7558, 37.6173),
        'tokyo': GeoPoint(35.6762, 139.6503),
        'new_york': GeoPoint(40.7128, -74.0060),
        'london': GeoPoint(51.5074, -0.1278),
        'yakutsk': GeoPoint(62.0355, 129.6755),
        'berlin': GeoPoint(52.5200, 13.4050),
    }

    def __init__(self, mode: SpoofMode = SpoofMode.STATIC):
        self._mode = mode
        self._position: Optional[GeoPoint] = None
        self._route: List[GeoPoint] = []
        self._route_idx = 0
        self._active = False
        self._history: List[GeoPoint] = []
        self._speed_mps = 1.4
        self._last_update = 0.0
        self._circle_center: Optional[GeoPoint] = None
        self._circle_radius = 100.0
        self._circle_angle = 0.0

    @property
    def mode(self) -> SpoofMode:
        return self._mode

    @property
    def is_active(self) -> bool:
        return self._active

    @property
    def position(self) -> Optional[GeoPoint]:
        return self._position

    def start(self, position: Optional[GeoPoint] = None):
        self._active = True
        if position:
            self._position = position
        elif not self._position:
            self._position = GeoPoint(0.0, 0.0)
        self._last_update = time.time()

    def stop(self):
        self._active = False

    def set_position(self, lat: float, lon: float, alt: float = 0.0):
        self._position = GeoPoint(lat=lat, lon=lon, alt=alt)
        self._history.append(self._position)

    def set_city(self, city: str) -> bool:
        pt = self.CITIES.get(city.lower())
        if pt:
            jitter_lat = random.uniform(-0.005, 0.005)
            jitter_lon = random.uniform(-0.005, 0.005)
            self._position = GeoPoint(pt.lat + jitter_lat, pt.lon + jitter_lon)
            self._history.append(self._position)
            return True
        return False

    def set_route(self, points: List[Tuple[float, float]]):
        self._route = [GeoPoint(lat=p[0], lon=p[1]) for p in points]
        self._route_idx = 0
        self._mode = SpoofMode.ROUTE

    def set_speed(self, mps: float):
        self._speed_mps = max(0.1, mps)

    def set_circle(self, center: GeoPoint, radius: float = 100.0):
        self._circle_center = center
        self._circle_radius = radius
        self._circle_angle = 0.0
        self._mode = SpoofMode.CIRCLE

    def tick(self) -> Optional[GeoPoint]:
        if not self._active or not self._position:
            return None
        now = time.time()
        dt = now - self._last_update if self._last_update else 0.1
        self._last_update = now
        if self._mode == SpoofMode.STATIC:
            jitter = random.uniform(-0.00001, 0.00001)
            pt = GeoPoint(self._position.lat + jitter, self._position.lon + jitter,
                          accuracy=random.uniform(5, 15))
        elif self._mode == SpoofMode.RANDOM_WALK:
            step = self._speed_mps * dt / 111320.0
            self._position = GeoPoint(
                self._position.lat + random.uniform(-step, step),
                self._position.lon + random.uniform(-step, step),
                accuracy=random.uniform(8, 20)
            )
            pt = self._position
        elif self._mode == SpoofMode.ROUTE:
            if self._route and self._route_idx < len(self._route):
                pt = self._route[self._route_idx]
                self._route_idx += 1
                self._position = pt
            else:
                pt = self._position
        elif self._mode == SpoofMode.CIRCLE:
            if self._circle_center:
                self._circle_angle += (self._speed_mps * dt) / self._circle_radius
                r_deg = self._circle_radius / 111320.0
                lat = self._circle_center.lat + r_deg * math.cos(self._circle_angle)
                lon = self._circle_center.lon + r_deg * math.sin(self._circle_angle)
                pt = GeoPoint(lat, lon, accuracy=random.uniform(5, 15))
                self._position = pt
            else:
                pt = self._position
        else:
            pt = self._position
        pt.timestamp = now
        self._history.append(pt)
        if len(self._history) > 1000:
            self._history = self._history[-500:]
        return pt

    def get_history(self, n: int = 50) -> List[GeoPoint]:
        return self._history[-n:]

    @property
    def total_distance(self) -> float:
        if len(self._history) < 2:
            return 0.0
        d = 0.0
        for i in range(1, len(self._history)):
            d += self._history[i-1].distance_to(self._history[i])
        return d

    def available_cities(self) -> List[str]:
        return list(self.CITIES.keys())
