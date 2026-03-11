""""Voice Call — P2P with STUN/TURN, mute, speaker, noise suppression."""
import time, os, struct, asyncio


STUN_SERVERS = [
    ("stun.l.google.com", 19302),
    ("stun1.l.google.com", 19302),
]


class CallState:
    IDLE = 0
    RINGING = 1
    ACTIVE = 2
    ENDED = 3


class VoiceCall:
    def __init__(self, peer_id, is_caller=True):
        self.peer_id = peer_id
        self.is_caller = is_caller
        self.state = CallState.IDLE
        self.muted = False
        self.speaker = False
        self.start_time = 0
        self.call_id = os.urandom(8)

    def start(self):
        self.state = CallState.RINGING

    def accept(self):
        self.state = CallState.ACTIVE
        self.start_time = time.time()

    def end(self):
        self.state = CallState.ENDED

    def toggle_mute(self):
        self.muted = not self.muted

    def toggle_speaker(self):
        self.speaker = not self.speaker

    @property
    def duration(self):
        if self.state != CallState.ACTIVE:
            return 0
        return time.time() - self.start_time

    @property
    def duration_str(self):
        d = int(self.duration)
        return f"{d//60:02d}:{d%60:02d}"


class NoiseSuppress:
    """RNNoise-based noise suppression."""
    def __init__(self):
        self.enabled = True

    def process(self, pcm_data: bytes) -> bytes:
        if not self.enabled:
            return pcm_data
        # RNNoise would process here
        return pcm_data
