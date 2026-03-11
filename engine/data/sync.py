""""BridEngine Sync — multi-device sync with vector clocks."""
import time
from typing import Dict, Any


class VectorClock:
    """Logical clock for causal ordering."""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self._clock: Dict[str, int] = {device_id: 0}

    def tick(self) -> Dict[str, int]:
        self._clock[self.device_id] = self._clock.get(self.device_id, 0) + 1
        return dict(self._clock)

    def merge(self, other: Dict[str, int]):
        for dev, ts in other.items():
            self._clock[dev] = max(self._clock.get(dev, 0), ts)
        self.tick()

    def __ge__(self, other):
        if isinstance(other, dict):
            return all(self._clock.get(k, 0) >= v for k, v in other.items())
        return NotImplemented


class DeltaLog:
    """Append-only log of changes for sync."""

    def __init__(self):
        self._entries = []

    def append(self, op: str, key: str, value: Any, vclock: dict):
        self._entries.append({
            "op": op, "key": key, "value": value,
            "vclock": vclock, "ts": time.time()
        })

    def since(self, vclock: dict):
        return [e for e in self._entries 
                if not all(e["vclock"].get(k, 0) <= v for k, v in vclock.items())]

    @property
    def size(self):
        return len(self._entries)


class SyncEngine:
    """LWW conflict resolution + delta sync."""

    def __init__(self, device_id: str):
        self.vc = VectorClock(device_id)
        self.log = DeltaLog()
        self._state = {}

    def set(self, key: str, value: Any):
        vc = self.vc.tick()
        self._state[key] = (value, vc, time.time())
        self.log.append("set", key, value, vc)

    def get(self, key: str, default=None):
        entry = self._state.get(key)
        return entry[0] if entry else default

    def merge_remote(self, entries: list):
        for e in entries:
            key = e["key"]
            if key not in self._state or e["ts"] > self._state[key][2]:
                self._state[key] = (e["value"], e["vclock"], e["ts"])
            self.vc.merge(e["vclock"])

    def get_delta(self, remote_vclock: dict):
        return self.log.since(remote_vclock)
