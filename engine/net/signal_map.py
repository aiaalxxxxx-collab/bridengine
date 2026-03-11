"""
BridEngine Feature #29 — Mesh Signal Strength Map
Realtime visualization of all mesh nodes signal strength on a map.
"""
import time, math, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

@dataclass
class SignalReading:
    node_id: bytes
    rssi: float        # dBm
    snr: float = 0.0   # dB
    lat: float = 0.0
    lon: float = 0.0
    timestamp: float = field(default_factory=time.time)
    transport: str = "ble"  # ble, wifi, lora

    @property
    def quality(self) -> str:
        if self.rssi > -50:
            return "excellent"
        elif self.rssi > -70:
            return "good"
        elif self.rssi > -85:
            return "fair"
        return "weak"

    @property
    def distance_estimate_m(self) -> float:
        # Free space path loss estimate
        if self.rssi >= 0:
            return 0.0
        n = 2.5  # path loss exponent (indoor)
        tx_power = -40  # typical BLE tx at 1m
        return 10 ** ((tx_power - self.rssi) / (10 * n))

@dataclass
class NodePosition:
    node_id: bytes
    lat: float
    lon: float
    last_seen: float = field(default_factory=time.time)
    avg_rssi: float = -80.0
    readings_count: int = 0

class SignalMap:
    def __init__(self, my_id: bytes):
        self._my_id = my_id
        self._readings: Dict[bytes, List[SignalReading]] = {}
        self._positions: Dict[bytes, NodePosition] = {}
        self._max_readings = 100
        self._coverage_grid: Dict[Tuple[int, int], float] = {}
        self._grid_resolution = 0.001  # ~100m

    @property
    def node_count(self) -> int:
        return len(self._positions)

    @property
    def total_readings(self) -> int:
        return sum(len(r) for r in self._readings.values())

    def add_reading(self, reading: SignalReading):
        nid = reading.node_id
        if nid not in self._readings:
            self._readings[nid] = []
        self._readings[nid].append(reading)
        if len(self._readings[nid]) > self._max_readings:
            self._readings[nid] = self._readings[nid][-self._max_readings//2:]
        avg_rssi = sum(r.rssi for r in self._readings[nid]) / len(self._readings[nid])
        self._positions[nid] = NodePosition(
            node_id=nid, lat=reading.lat, lon=reading.lon,
            avg_rssi=avg_rssi, readings_count=len(self._readings[nid]),
        )
        if reading.lat and reading.lon:
            gx = int(reading.lat / self._grid_resolution)
            gy = int(reading.lon / self._grid_resolution)
            self._coverage_grid[(gx, gy)] = max(
                self._coverage_grid.get((gx, gy), -100), reading.rssi
            )

    def get_node(self, node_id: bytes) -> Optional[NodePosition]:
        return self._positions.get(node_id)

    def get_readings(self, node_id: bytes, limit: int = 20) -> List[SignalReading]:
        return self._readings.get(node_id, [])[-limit:]

    def get_all_nodes(self) -> List[NodePosition]:
        return list(self._positions.values())

    def get_nodes_by_quality(self, quality: str) -> List[NodePosition]:
        result = []
        for nid, pos in self._positions.items():
            readings = self._readings.get(nid, [])
            if readings and readings[-1].quality == quality:
                result.append(pos)
        return result

    def get_coverage(self, rect: Tuple[float, float, float, float]) -> Dict[Tuple[int, int], float]:
        min_lat, min_lon, max_lat, max_lon = rect
        gx1 = int(min_lat / self._grid_resolution)
        gy1 = int(min_lon / self._grid_resolution)
        gx2 = int(max_lat / self._grid_resolution)
        gy2 = int(max_lon / self._grid_resolution)
        result = {}
        for gx in range(gx1, gx2 + 1):
            for gy in range(gy1, gy2 + 1):
                if (gx, gy) in self._coverage_grid:
                    result[(gx, gy)] = self._coverage_grid[(gx, gy)]
        return result

    @property
    def coverage_area(self) -> int:
        return len(self._coverage_grid)

    def strongest_node(self) -> Optional[NodePosition]:
        if not self._positions:
            return None
        return max(self._positions.values(), key=lambda p: p.avg_rssi)

    def weakest_node(self) -> Optional[NodePosition]:
        if not self._positions:
            return None
        return min(self._positions.values(), key=lambda p: p.avg_rssi)

    def remove_stale(self, max_age_seconds: float = 3600) -> int:
        cutoff = time.time() - max_age_seconds
        stale = [nid for nid, pos in self._positions.items() if pos.last_seen < cutoff]
        for nid in stale:
            del self._positions[nid]
            self._readings.pop(nid, None)
        return len(stale)

    def stats(self) -> dict:
        return {
            'nodes': self.node_count,
            'readings': self.total_readings,
            'coverage_cells': self.coverage_area,
        }
