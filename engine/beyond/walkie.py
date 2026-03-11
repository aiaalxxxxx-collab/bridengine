""""Walkie-Talkie — push-to-talk over mesh."""
import time, os


class WalkieTalkie:
    def __init__(self, my_id):
        self.my_id = my_id
        self.channel = None
        self.transmitting = False
        self._start = 0

    def join_channel(self, channel_id):
        self.channel = channel_id

    def leave_channel(self):
        self.channel = None
        self.transmitting = False

    def push(self):
        self.transmitting = True
        self._start = time.time()

    def release(self) -> float:
        self.transmitting = False
        duration = time.time() - self._start
        return duration

    @property
    def duration(self):
        if not self.transmitting: return 0
        return time.time() - self._start


class WalkieChannel:
    def __init__(self, name):
        self.id = os.urandom(8)
        self.name = name
        self.members = set()
        self.active_speaker = None

    def join(self, peer_id):
        self.members.add(peer_id)

    def leave(self, peer_id):
        self.members.discard(peer_id)
        if self.active_speaker == peer_id:
            self.active_speaker = None

    def claim(self, peer_id):
        if self.active_speaker is None:
            self.active_speaker = peer_id
            return True
        return False

    def release(self, peer_id):
        if self.active_speaker == peer_id:
            self.active_speaker = None
