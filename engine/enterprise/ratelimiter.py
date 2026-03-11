"""
BridEngine Feature #95 — Rate Limiter
Protocol-level spam protection. Token bucket + sliding window.
"""
import time
from dataclasses import dataclass, field
from typing import Optional, Dict
from enum import Enum

class LimitStrategy(Enum):
    TOKEN_BUCKET = "token_bucket"
    SLIDING_WINDOW = "sliding_window"

@dataclass
class RateBucket:
    tokens: float
    max_tokens: float
    refill_rate: float  # tokens per second
    last_refill: float = field(default_factory=time.time)
    total_allowed: int = 0
    total_denied: int = 0

@dataclass
class RuleConfig:
    name: str
    max_requests: int
    window_seconds: float
    strategy: LimitStrategy = LimitStrategy.TOKEN_BUCKET

class RateLimiter:
    def __init__(self):
        self._rules: Dict[str, RuleConfig] = {}
        self._buckets: Dict[str, RateBucket] = {}
        self._windows: Dict[str, list] = {}
        self._blocked: set = set()

    @property
    def rule_count(self) -> int:
        return len(self._rules)

    def add_rule(self, name: str, max_requests: int, window_seconds: float,
                 strategy: LimitStrategy = LimitStrategy.TOKEN_BUCKET) -> RuleConfig:
        rule = RuleConfig(name=name, max_requests=max_requests,
                          window_seconds=window_seconds, strategy=strategy)
        self._rules[name] = rule
        return rule

    def check(self, rule_name: str, key: str) -> bool:
        if key in self._blocked:
            return False
        rule = self._rules.get(rule_name)
        if not rule:
            return True
        bucket_key = f"{rule_name}:{key}"
        if rule.strategy == LimitStrategy.TOKEN_BUCKET:
            return self._check_bucket(bucket_key, rule)
        else:
            return self._check_window(bucket_key, rule)

    def _check_bucket(self, key: str, rule: RuleConfig) -> bool:
        now = time.time()
        if key not in self._buckets:
            self._buckets[key] = RateBucket(
                tokens=rule.max_requests, max_tokens=rule.max_requests,
                refill_rate=rule.max_requests / rule.window_seconds)
        b = self._buckets[key]
        elapsed = now - b.last_refill
        b.tokens = min(b.max_tokens, b.tokens + elapsed * b.refill_rate)
        b.last_refill = now
        if b.tokens >= 1:
            b.tokens -= 1
            b.total_allowed += 1
            return True
        b.total_denied += 1
        return False

    def _check_window(self, key: str, rule: RuleConfig) -> bool:
        now = time.time()
        if key not in self._windows:
            self._windows[key] = []
        window = self._windows[key]
        cutoff = now - rule.window_seconds
        self._windows[key] = [t for t in window if t > cutoff]
        if len(self._windows[key]) < rule.max_requests:
            self._windows[key].append(now)
            return True
        return False

    def block(self, key: str):
        self._blocked.add(key)

    def unblock(self, key: str):
        self._blocked.discard(key)

    def is_blocked(self, key: str) -> bool:
        return key in self._blocked

    def get_remaining(self, rule_name: str, key: str) -> int:
        rule = self._rules.get(rule_name)
        if not rule:
            return 0
        bucket_key = f"{rule_name}:{key}"
        if rule.strategy == LimitStrategy.TOKEN_BUCKET:
            b = self._buckets.get(bucket_key)
            return int(b.tokens) if b else rule.max_requests
        else:
            now = time.time()
            window = self._windows.get(bucket_key, [])
            cutoff = now - rule.window_seconds
            current = len([t for t in window if t > cutoff])
            return max(0, rule.max_requests - current)

    def reset(self, rule_name: str, key: str):
        bucket_key = f"{rule_name}:{key}"
        self._buckets.pop(bucket_key, None)
        self._windows.pop(bucket_key, None)

    def stats(self) -> dict:
        total_allowed = sum(b.total_allowed for b in self._buckets.values())
        total_denied = sum(b.total_denied for b in self._buckets.values())
        return {'rules': self.rule_count, 'allowed': total_allowed,
                'denied': total_denied, 'blocked': len(self._blocked)}
