""""Dead Drop — GPS-tagged encrypted message drops, spy-mode geocache."""
import os, time, math

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000; p = math.pi/180
    a = math.sin((lat2-lat1)*p/2)**2 + math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2
    return 2*R*math.asin(math.sqrt(a))


class DeadDrop:
    def __init__(self, lat, lon, payload, radius=50, ttl=86400, creator=None):
        self.id = os.urandom(8)
        self.lat = lat
        self.lon = lon
        self.payload = payload  # encrypted
        self.radius = radius  # meters
        self.ttl = ttl
        self.creator = creator
        self.ts = time.time()
        self.collected_by = []

    @property
    def expired(self):
        return time.time() - self.ts > self.ttl

    def can_collect(self, lat, lon):
        dist = haversine(self.lat, self.lon, lat, lon)
        return dist <= self.radius and not self.expired

    def collect(self, peer_id, lat, lon):
        if self.can_collect(lat, lon) and peer_id not in self.collected_by:
            self.collected_by.append(peer_id)
            return self.payload
        return None


class DeadDropManager:
    def __init__(self):
        self._drops = {}

    def place(self, lat, lon, payload, radius=50, ttl=86400, creator=None):
        dd = DeadDrop(lat, lon, payload, radius, ttl, creator)
        self._drops[dd.id] = dd
        return dd

    def nearby(self, lat, lon, max_radius=1000):
        results = []
        for dd in self._drops.values():
            if not dd.expired:
                dist = haversine(lat, lon, dd.lat, dd.lon)
                if dist <= max_radius:
                    results.append((dd, dist))
        return sorted(results, key=lambda x: x[1])

    def cleanup(self):
        self._drops = {k: v for k, v in self._drops.items() if not v.expired}
