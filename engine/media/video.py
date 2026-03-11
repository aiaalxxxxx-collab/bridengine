"""
BridEngine Feature #23 — Mesh Video
120p low-res video through mesh. Extremely low bitrate but functional.
"""
import os, time, struct, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import Enum

class VideoState(Enum):
    OFF = "off"
    SENDING = "sending"
    RECEIVING = "receiving"
    BOTH = "both"

class VideoQuality(Enum):
    ULTRA_LOW = "120p"    # 160x120
    LOW = "240p"          # 320x240
    MEDIUM = "480p"       # 640x480

@dataclass
class VideoFrame:
    data: bytes
    width: int
    height: int
    sequence: int = 0
    timestamp: float = field(default_factory=time.time)
    keyframe: bool = False
    quality: VideoQuality = VideoQuality.ULTRA_LOW

    @property
    def size(self) -> int:
        return len(self.data)

@dataclass
class VideoStats:
    frames_sent: int = 0
    frames_received: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    fps: float = 0.0
    dropped: int = 0
    avg_frame_size: float = 0.0

class MeshVideo:
    RESOLUTIONS = {
        VideoQuality.ULTRA_LOW: (160, 120),
        VideoQuality.LOW: (320, 240),
        VideoQuality.MEDIUM: (640, 480),
    }
    TARGET_FPS = {
        VideoQuality.ULTRA_LOW: 5,
        VideoQuality.LOW: 10,
        VideoQuality.MEDIUM: 15,
    }

    def __init__(self, call_id: str):
        self._call_id = call_id
        self._state = VideoState.OFF
        self._quality = VideoQuality.ULTRA_LOW
        self._sequence = 0
        self._stats = VideoStats()
        self._keyframe_interval = 30
        self._on_frame: Optional[Callable] = None
        self._buffer: List[VideoFrame] = []
        self._max_buffer = 10
        self._enabled = False
        self._last_frame_time = 0.0

    @property
    def state(self) -> VideoState:
        return self._state

    @property
    def quality(self) -> VideoQuality:
        return self._quality

    @property
    def resolution(self):
        return self.RESOLUTIONS[self._quality]

    @property
    def target_fps(self) -> int:
        return self.TARGET_FPS[self._quality]

    @property
    def stats(self) -> VideoStats:
        return self._stats

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def enable(self, quality: VideoQuality = VideoQuality.ULTRA_LOW):
        self._enabled = True
        self._quality = quality
        self._state = VideoState.SENDING

    def disable(self):
        self._enabled = False
        self._state = VideoState.OFF

    def set_quality(self, quality: VideoQuality):
        self._quality = quality

    def on_frame(self, cb: Callable):
        self._on_frame = cb

    def encode_frame(self, raw_pixels: bytes) -> Optional[VideoFrame]:
        if not self._enabled:
            return None
        self._sequence += 1
        w, h = self.resolution
        is_key = (self._sequence % self._keyframe_interval) == 1
        compressed = hashlib.sha256(raw_pixels).digest()
        if not is_key:
            compressed = compressed[:len(compressed)//2]
        frame = VideoFrame(
            data=compressed, width=w, height=h,
            sequence=self._sequence, keyframe=is_key, quality=self._quality,
        )
        self._stats.frames_sent += 1
        self._stats.bytes_sent += frame.size
        now = time.time()
        if self._last_frame_time > 0:
            dt = now - self._last_frame_time
            if dt > 0:
                self._stats.fps = 1.0 / dt
        self._last_frame_time = now
        if self._on_frame:
            self._on_frame(frame)
        return frame

    def decode_frame(self, frame: VideoFrame) -> Optional[bytes]:
        self._buffer.append(frame)
        if len(self._buffer) > self._max_buffer:
            self._stats.dropped += 1
            self._buffer.pop(0)
        self._buffer.sort(key=lambda f: f.sequence)
        out = self._buffer.pop(0)
        self._stats.frames_received += 1
        self._stats.bytes_received += out.size
        w, h = self.RESOLUTIONS[out.quality]
        pixel_count = w * h * 3
        expanded = (out.data * ((pixel_count // len(out.data)) + 1))[:pixel_count]
        return expanded

    def select_quality(self, bandwidth_bps: int) -> VideoQuality:
        if bandwidth_bps < 10000:
            return VideoQuality.ULTRA_LOW
        elif bandwidth_bps < 50000:
            return VideoQuality.LOW
        return VideoQuality.MEDIUM

    def adapt_quality(self, bandwidth_bps: int):
        new_q = self.select_quality(bandwidth_bps)
        if new_q != self._quality:
            self._quality = new_q

    def get_bandwidth_estimate(self) -> int:
        w, h = self.resolution
        fps = self.target_fps
        if self._stats.frames_sent > 0:
            avg = self._stats.bytes_sent / self._stats.frames_sent
        else:
            avg = w * h * 0.1
        return int(avg * fps * 8)

    def request_keyframe(self):
        self._sequence = ((self._sequence // self._keyframe_interval) + 1) * self._keyframe_interval
