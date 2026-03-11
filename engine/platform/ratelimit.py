"""
BridEngine Feature #54 — Rate Limiter
Token bucket + sliding window. Per-user, per-endpoint, global.
"""
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class LimitScope(Enum):
    GLOBAL = "global"
    USER = "user"
    ENDPOINT = "endpoint"
    CHAT = "chat"

@dataclass
class RateLimit:
    max_requests: int
    window_seconds: float
    scope: LimitScope = LimitScope.USER

@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    reset_after: float
    limit: int

class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        self._capacity = capacity
        self._tokens = float(capacity)
        self._refill_rate = refill_rate
        self._last_refill = time.time()

    @property
    def tokens(self) -> int:
        self._refill()
        return int(self._tokens)

    @property
    def capacity(self) -> int:
        return self._capacity

    def _refill(self):
        now = time.time()
        elapsed = now - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._refill_rate)
        self._last_refill = now

    def consume(self, tokens: int = 1) -> bool:
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False

    def reset(self):
        self._tokens = float(self._capacity)
        self._last_refill = time.time()

class RateLimiter:
    def __init__(self):
        self._limits: Dict[str, RateLimit] = {}
        self._buckets: Dict[str, TokenBucket] = {}
        self._windows: Dict[str, List[float]] = {}
        self._total_allowed = 0
        self._total_denied = 0
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def total_allowed(self) -> int:
        return self._total_allowed

    @property
    def total_denied(self) -> int:
        return self._total_denied

    def enable(self):
        self._enabled = True

    def disable(self):
        self._enabled = False

    def add_limit(self, name: str, max_requests: int, window_seconds: float,
                  scope: LimitScope = LimitScope.USER):
        self._limits[name] = RateLimit(max_requests, window_seconds, scope)

    def check(self, name: str, key: str = "global") -> RateLimitResult:
        if not self._enabled:
            return RateLimitResult(True, 999, 0, 999)
        limit = self._limits.get(name)
        if not limit:
            return RateLimitResult(True, 999, 0, 999)
        bucket_key = f"{name}:{key}"
        if bucket_key not in self._windows:
            self._windows[bucket_key] = []
        now = time.time()
        window = self._windows[bucket_key]
        window[:] = [t for t in window if now - t < limit.window_seconds]
        if len(window) >= limit.max_requests:
            self._total_denied += 1
            oldest = window[0] if window else now
            reset = limit.window_seconds - (now - oldest)
            return RateLimitResult(False, 0, max(0, reset), limit.max_requests)
        window.append(now)
        self._total_allowed += 1
        remaining = limit.max_requests - len(window)
        return RateLimitResult(True, remaining, 0, limit.max_requests)

    def get_bucket(self, name: str, capacity: int = 10, refill_rate: float = 1.0) -> TokenBucket:
        if name not in self._buckets:
            self._buckets[name] = TokenBucket(capacity, refill_rate)
        return self._buckets[name]

    def reset(self, name: str, key: str = "global"):
        bucket_key = f"{name}:{key}"
        self._windows.pop(bucket_key, None)

    def reset_all(self):
        self._windows.clear()
        for b in self._buckets.values():
            b.reset()

    def get_usage(self, name: str, key: str = "global") -> int:
        bucket_key = f"{name}:{key}"
        limit = self._limits.get(name)
        if not limit:
            return 0
        now = time.time()
        window = self._windows.get(bucket_key, [])
        return sum(1 for t in window if now - t < limit.window_seconds)

    def stats(self) -> dict:
        return {
            'limits': len(self._limits),
            'allowed': self._total_allowed,
            'denied': self._total_denied,
            'buckets': len(self._buckets),
        }
