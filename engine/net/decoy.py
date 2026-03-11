"""
BridEngine Feature #10 — Decoy Traffic Generator
Constantly sends fake encrypted packets so real traffic is indistinguishable.
"""
import os, time, random, hashlib, struct, threading
from dataclasses import dataclass, field
from typing import Callable, Optional, List
from enum import Enum

class DecoyPattern(Enum):
    CONSTANT = "constant"
    RANDOM = "random"
    MIMIC = "mimic"
    BURST = "burst"

@dataclass
class DecoyPacket:
    payload: bytes
    timestamp: float
    size: int
    is_decoy: bool = True

class DecoyTrafficGenerator:
    HEADER = b'\xDE\xC0'

    def __init__(self, key: Optional[bytes] = None, pattern: DecoyPattern = DecoyPattern.CONSTANT):
        self._key = key or os.urandom(32)
        self._pattern = pattern
        self._running = False
        self._packets_sent = 0
        self._bytes_sent = 0
        self._min_size = 64
        self._max_size = 1024
        self._interval = 1.0
        self._callbacks: List[Callable] = []
        self._history: List[DecoyPacket] = []
        self._max_history = 1000
        self._real_sizes: List[int] = []

    @property
    def pattern(self) -> DecoyPattern:
        return self._pattern

    @pattern.setter
    def pattern(self, p: DecoyPattern):
        self._pattern = p

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def packets_sent(self) -> int:
        return self._packets_sent

    @property
    def bytes_sent(self) -> int:
        return self._bytes_sent

    def set_interval(self, seconds: float):
        self._interval = max(0.01, seconds)

    def set_size_range(self, min_size: int, max_size: int):
        self._min_size = max(16, min_size)
        self._max_size = max(self._min_size, max_size)

    def on_packet(self, cb: Callable):
        self._callbacks.append(cb)

    def record_real_size(self, size: int):
        self._real_sizes.append(size)
        if len(self._real_sizes) > 100:
            self._real_sizes = self._real_sizes[-100:]

    def generate_packet(self) -> DecoyPacket:
        if self._pattern == DecoyPattern.CONSTANT:
            size = (self._min_size + self._max_size) // 2
        elif self._pattern == DecoyPattern.RANDOM:
            size = random.randint(self._min_size, self._max_size)
        elif self._pattern == DecoyPattern.MIMIC:
            if self._real_sizes:
                size = random.choice(self._real_sizes)
                size += random.randint(-16, 16)
                size = max(self._min_size, min(self._max_size, size))
            else:
                size = random.randint(self._min_size, self._max_size)
        elif self._pattern == DecoyPattern.BURST:
            size = self._max_size if random.random() < 0.3 else self._min_size
        else:
            size = self._min_size
        nonce = os.urandom(8)
        payload = self.HEADER + nonce + os.urandom(size - 10)
        pkt = DecoyPacket(payload=payload, timestamp=time.time(), size=len(payload))
        self._packets_sent += 1
        self._bytes_sent += len(payload)
        if len(self._history) >= self._max_history:
            self._history = self._history[-self._max_history // 2:]
        self._history.append(pkt)
        for cb in self._callbacks:
            cb(pkt)
        return pkt

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def tick(self) -> Optional[DecoyPacket]:
        if not self._running:
            return None
        return self.generate_packet()

    def is_decoy(self, packet: bytes) -> bool:
        return len(packet) >= 2 and packet[:2] == self.HEADER

    def stats(self) -> dict:
        return {
            'packets_sent': self._packets_sent,
            'bytes_sent': self._bytes_sent,
            'pattern': self._pattern.value,
            'running': self._running,
            'interval': self._interval,
        }

    def reset_stats(self):
        self._packets_sent = 0
        self._bytes_sent = 0
        self._history.clear()

    def recent_packets(self, n: int = 10) -> List[DecoyPacket]:
        return self._history[-n:]
