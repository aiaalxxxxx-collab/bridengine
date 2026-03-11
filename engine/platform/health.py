"""
BridEngine Feature #58 — Health Monitor
System health checks. Memory, CPU, uptime. Self-diagnostics.
"""
import time, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import Enum

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

@dataclass
class HealthCheck:
    name: str
    status: HealthStatus
    message: str = ""
    duration_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)

@dataclass
class SystemMetrics:
    uptime_seconds: float = 0.0
    memory_used_mb: float = 0.0
    active_connections: int = 0
    messages_per_second: float = 0.0
    error_rate: float = 0.0

class HealthMonitor:
    def __init__(self):
        self._start_time = time.time() - 0.001
        self._checks: Dict[str, Callable] = {}
        self._results: Dict[str, HealthCheck] = {}
        self._history: List[Dict[str, HealthCheck]] = []
        self._metrics = SystemMetrics()
        self._thresholds = {
            'memory_mb': 512, 'error_rate': 0.05, 'connections': 1000
        }
        self._callbacks: Dict[HealthStatus, List[Callable]] = {}

    @property
    def uptime(self) -> float:
        return time.time() - self._start_time

    @property
    def overall_status(self) -> HealthStatus:
        if not self._results:
            return HealthStatus.UNKNOWN
        statuses = [r.status for r in self._results.values()]
        if all(s == HealthStatus.HEALTHY for s in statuses):
            return HealthStatus.HEALTHY
        if any(s == HealthStatus.UNHEALTHY for s in statuses):
            return HealthStatus.UNHEALTHY
        return HealthStatus.DEGRADED

    def register_check(self, name: str, check_fn: Callable):
        self._checks[name] = check_fn

    def on_status(self, status: HealthStatus, callback: Callable):
        if status not in self._callbacks:
            self._callbacks[status] = []
        self._callbacks[status].append(callback)

    def run_checks(self) -> Dict[str, HealthCheck]:
        results = {}
        for name, fn in self._checks.items():
            t0 = time.time()
            try:
                status, msg = fn()
                duration = (time.time() - t0) * 1000
                results[name] = HealthCheck(name, status, msg, duration)
            except Exception as e:
                duration = (time.time() - t0) * 1000
                results[name] = HealthCheck(name, HealthStatus.UNHEALTHY, str(e), duration)
        self._results = results
        self._history.append(dict(results))
        for status in set(r.status for r in results.values()):
            for cb in self._callbacks.get(status, []):
                cb(results)
        return results

    def set_metric(self, key: str, value: float):
        if hasattr(self._metrics, key):
            setattr(self._metrics, key, value)

    def get_metrics(self) -> SystemMetrics:
        self._metrics.uptime_seconds = self.uptime
        return self._metrics

    def check_thresholds(self) -> List[str]:
        warnings = []
        if self._metrics.memory_used_mb > self._thresholds['memory_mb']:
            warnings.append("memory_high")
        if self._metrics.error_rate > self._thresholds['error_rate']:
            warnings.append("error_rate_high")
        if self._metrics.active_connections > self._thresholds['connections']:
            warnings.append("connections_high")
        return warnings

    def set_threshold(self, key: str, value: float):
        self._thresholds[key] = value

    def get_last_results(self) -> Dict[str, HealthCheck]:
        return dict(self._results)

    def get_history(self, limit: int = 10) -> List[Dict]:
        return self._history[-limit:]

    def is_healthy(self) -> bool:
        return self.overall_status == HealthStatus.HEALTHY

    def stats(self) -> dict:
        return {
            'status': self.overall_status.value,
            'uptime': round(self.uptime, 2),
            'checks': len(self._checks),
            'history': len(self._history),
        }
