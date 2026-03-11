""""Emergency SOS — panic broadcast, GPS, auto-repeat, override DND."""
import os, time


class SOSBeacon:
    REPEAT_INTERVAL = 30  # seconds

    def __init__(self, sender, lat=None, lon=None, message="EMERGENCY SOS"):
        self.id = os.urandom(8)
        self.sender = sender
        self.lat = lat
        self.lon = lon
        self.message = message
        self.ts = time.time()
        self.active = True
        self.repeat_count = 0

    def should_repeat(self):
        if not self.active: return False
        return time.time() - self.ts > self.REPEAT_INTERVAL * (self.repeat_count + 1)

    def repeat(self):
        self.repeat_count += 1
        return {
            "type": "SOS", "sender": self.sender,
            "lat": self.lat, "lon": self.lon,
            "message": self.message, "repeat": self.repeat_count,
            "override_dnd": True,
        }

    def cancel(self):
        self.active = False
