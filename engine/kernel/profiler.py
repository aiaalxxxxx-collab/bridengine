"""
BOSS 4: PERF MONITOR — FPS, memory, P50/P95/P99 latency.
"""
import time, os, statistics
from typing import Dict, List
from collections import deque, defaultdict
from dataclasses import dataclass


@dataclass
class FrameStats:
    timestamp: float
    duration_ms: float


class FPSCounter:
    def __init__(self, window_size: int = 120):
        self._frames: deque = deque(maxlen=window_size)
        self._last_time = time.monotonic()

    def tick(self) -> float:
        now = time.monotonic()
        dt = (now - self._last_time) * 1000
        self._frames.append(FrameStats(timestamp=now, duration_ms=dt))
        self._last_time = now
        return dt

    @property
    def fps(self) -> float:
        if len(self._frames) < 2:
            return 0.0
        total = self._frames[-1].timestamp - self._frames[0].timestamp
        return (len(self._frames) - 1) / total if total > 0 else 0.0

    @property
    def avg_frame_time(self) -> float:
        if not self._frames:
            return 0.0
        return statistics.mean(f.duration_ms for f in self._frames)

    @property
    def frame_time_histogram(self) -> Dict[str, int]:
        buckets = {"<8ms": 0, "8-16ms": 0, "16-33ms": 0, "33-50ms": 0, ">50ms": 0}
        for f in self._frames:
            if f.duration_ms < 8: buckets["<8ms"] += 1
            elif f.duration_ms < 16: buckets["8-16ms"] += 1
            elif f.duration_ms < 33: buckets["16-33ms"] += 1
            elif f.duration_ms < 50: buckets["33-50ms"] += 1
            else: buckets[">50ms"] += 1
        return buckets


class MemoryTracker:
    def snapshot(self) -> Dict[str, float]:
        try:
            import psutil
            mem = psutil.Process(os.getpid()).memory_info()
            return {"rss_mb": mem.rss / 1048576, "vms_mb": mem.vms / 1048576}
        except ImportError:
            return {"rss_mb": 0, "note": "install psutil"}


class LatencyTracker:
    def __init__(self, max_samples: int = 1000):
        self._samples: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_samples))

    def record(self, task_type: str, latency_ms: float):
        self._samples[task_type].append(latency_ms)

    def percentiles(self, task_type: str) -> Dict[str, float]:
        samples = sorted(self._samples.get(task_type, []))
        if len(samples) < 2:
            return {"p50": 0, "p95": 0, "p99": 0}
        n = len(samples)
        return {"p50": samples[int(n*0.5)], "p95": samples[int(n*0.95)], "p99": samples[min(int(n*0.99), n-1)]}

    def all_stats(self) -> Dict[str, Dict[str, float]]:
        return {tt: self.percentiles(tt) for tt in self._samples}


class PerfMonitor:
    def __init__(self):
        self.fps = FPSCounter()
        self.memory = MemoryTracker()
        self.latency = LatencyTracker()
        self._enabled = True
        self._start_time = time.monotonic()

    def tick(self) -> float:
        return self.fps.tick() if self._enabled else 0.0

    def record_task(self, task_type: str, latency_ms: float):
        if self._enabled:
            self.latency.record(task_type, latency_ms)

    def report(self) -> Dict:
        return {
            "uptime_s": round(time.monotonic() - self._start_time, 1),
            "fps": round(self.fps.fps, 1),
            "avg_frame_ms": round(self.fps.avg_frame_time, 2),
            "frame_histogram": self.fps.frame_time_histogram,
            "memory": self.memory.snapshot(),
            "latency": self.latency.all_stats(),
        }
