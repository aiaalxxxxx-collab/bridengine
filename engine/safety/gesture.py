"""
BridEngine Feature #12 — Panic Wipe Gesture
Shake phone 5 times = instant data destruction.
"""
import time, os, hashlib
from dataclasses import dataclass, field
from typing import List, Callable, Optional, Tuple
from enum import Enum

class GestureType(Enum):
    SHAKE = "shake"
    VOLUME_COMBO = "volume_combo"
    POWER_TAP = "power_tap"
    CUSTOM = "custom"

class WipeScope(Enum):
    MESSAGES = "messages"
    KEYS = "keys"
    FILES = "files"
    WALLET = "wallet"
    FULL = "full"

@dataclass
class PanicConfig:
    gesture: GestureType = GestureType.SHAKE
    threshold: int = 5
    window_seconds: float = 3.0
    confirmation: bool = False
    scopes: List[WipeScope] = field(default_factory=lambda: [WipeScope.FULL])
    cooldown: float = 10.0
    decoy_after_wipe: bool = True

@dataclass
class AccelSample:
    x: float
    y: float
    z: float
    timestamp: float = field(default_factory=time.time)

    @property
    def magnitude(self) -> float:
        return (self.x**2 + self.y**2 + self.z**2) ** 0.5

class PanicWipe:
    SHAKE_THRESHOLD = 25.0

    def __init__(self, config: Optional[PanicConfig] = None):
        self._config = config or PanicConfig()
        self._samples: List[AccelSample] = []
        self._shake_times: List[float] = []
        self._armed = True
        self._triggered = False
        self._last_trigger: float = 0
        self._wipe_callbacks: List[Callable] = []
        self._wiped_scopes: List[WipeScope] = []
        self._wipe_log: List[dict] = []

    @property
    def config(self) -> PanicConfig:
        return self._config

    @property
    def is_armed(self) -> bool:
        return self._armed

    @property
    def was_triggered(self) -> bool:
        return self._triggered

    @property
    def wiped_scopes(self) -> List[WipeScope]:
        return self._wiped_scopes

    def arm(self):
        self._armed = True

    def disarm(self):
        self._armed = False

    def on_wipe(self, cb: Callable):
        self._wipe_callbacks.append(cb)

    def feed_accelerometer(self, x: float, y: float, z: float) -> bool:
        if not self._armed:
            return False
        now = time.time()
        sample = AccelSample(x=x, y=y, z=z, timestamp=now)
        self._samples.append(sample)
        if len(self._samples) > 100:
            self._samples = self._samples[-50:]
        if sample.magnitude > self.SHAKE_THRESHOLD:
            self._shake_times.append(now)
        cutoff = now - self._config.window_seconds
        self._shake_times = [t for t in self._shake_times if t > cutoff]
        if len(self._shake_times) >= self._config.threshold:
            if now - self._last_trigger > self._config.cooldown:
                return self._execute_wipe()
        return False

    def feed_gesture(self, gesture: GestureType) -> bool:
        if not self._armed:
            return False
        if gesture == self._config.gesture:
            now = time.time()
            if now - self._last_trigger > self._config.cooldown:
                return self._execute_wipe()
        return False

    def _execute_wipe(self) -> bool:
        now = time.time()
        self._triggered = True
        self._last_trigger = now
        self._wiped_scopes = list(self._config.scopes)
        entry = {
            'timestamp': now,
            'gesture': self._config.gesture.value,
            'scopes': [s.value for s in self._config.scopes],
        }
        self._wipe_log.append(entry)
        for cb in self._wipe_callbacks:
            cb(self._config.scopes)
        return True

    def force_trigger(self) -> bool:
        if not self._armed:
            return False
        return self._execute_wipe()

    def reset(self):
        self._triggered = False
        self._shake_times.clear()
        self._samples.clear()

    @property
    def shake_count(self) -> int:
        now = time.time()
        cutoff = now - self._config.window_seconds
        return len([t for t in self._shake_times if t > cutoff])

    @property
    def wipe_log(self) -> List[dict]:
        return list(self._wipe_log)

    def should_show_decoy(self) -> bool:
        return self._triggered and self._config.decoy_after_wipe
