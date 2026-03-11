""""Mesh Chat Rooms — location-based ephemeral rooms."""
import os, time, math


class MeshRoom:
    def __init__(self, name, lat, lon, radius=500, creator=None):
        self.id = os.urandom(8)
        self.name = name
        self.lat = lat
        self.lon = lon
        self.radius = radius
        self.creator = creator
        self.members = set()
        self.messages = []
        self.created = time.time()

    def join(self, peer_id):
        self.members.add(peer_id)

    def leave(self, peer_id):
        self.members.discard(peer_id)

    def send(self, peer_id, text):
        msg = {"sender": peer_id, "text": text, "ts": time.time()}
        self.messages.append(msg)
        return msg

    @property
    def count(self):
        return len(self.members)
