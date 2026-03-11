""""Group Call — full-mesh P2P (4-5), SFU fallback (5+)."""
import time


class GroupCall:
    MAX_P2P = 5

    def __init__(self, group_id):
        self.group_id = group_id
        self.participants = []
        self.start_time = 0
        self.mode = "p2p"

    def join(self, peer_id):
        if peer_id not in self.participants:
            self.participants.append(peer_id)
        if len(self.participants) > self.MAX_P2P:
            self.mode = "sfu"
        if self.start_time == 0:
            self.start_time = time.time()

    def leave(self, peer_id):
        if peer_id in self.participants:
            self.participants.remove(peer_id)
        if len(self.participants) <= self.MAX_P2P:
            self.mode = "p2p"

    @property
    def count(self):
        return len(self.participants)

    @property
    def duration(self):
        if self.start_time == 0: return 0
        return time.time() - self.start_time

    @property
    def is_sfu(self):
        return self.mode == "sfu"
