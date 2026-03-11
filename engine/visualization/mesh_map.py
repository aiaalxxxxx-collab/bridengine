"""
BridNet — Mesh Map: Real-time mesh network visualization
Killer feature: circles = devices, lines = connections, pulse on message.
RSSI → distance in meters. Nothing like this in Briar/Bridgefy.
"""
import math
import time
import hashlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class MapNode:
    """A device on the mesh map."""
    node_id: str
    name: str
    x: float = 0.0           # canvas position
    y: float = 0.0
    rssi: int = -70           # signal strength
    distance_m: float = 0.0   # calculated distance in meters
    is_self: bool = False
    is_online: bool = True
    last_seen: float = 0.0
    public_key_hash: str = ""
    color: str = "#7c5ce7"
    pulse_until: float = 0.0  # timestamp when pulse animation ends


@dataclass
class MapLink:
    """A connection between two devices."""
    node_a: str
    node_b: str
    rssi: int = -70
    transport: str = "BLE"    # "BLE", "WiFi", "LoRa"
    active: bool = True
    last_message: float = 0.0  # timestamp of last message through this link
    bandwidth_kbps: float = 0.0


@dataclass
class PulseEvent:
    """Animation event: message traveling along a link."""
    source_id: str
    target_id: str
    progress: float = 0.0     # 0.0 → 1.0
    started: float = 0.0
    duration: float = 1.0     # seconds
    color: str = "#a29bfe"


class RSSICalculator:
    """Convert RSSI to distance in meters."""

    # Measured Power = RSSI at 1 meter (device-specific, -69 is typical)
    DEFAULT_MEASURED_POWER = -69
    # Path loss exponent (2 = free space, 3-4 = indoors with obstacles)
    DEFAULT_N = 2.5

    @staticmethod
    def rssi_to_distance(rssi: int, measured_power: int = -69, n: float = 2.5) -> float:
        """
        Formula: distance = 10 ^ ((measured_power - rssi) / (10 * n))
        Returns distance in meters.
        """
        if rssi == 0:
            return -1.0
        return round(10 ** ((measured_power - rssi) / (10 * n)), 2)

    @staticmethod
    def distance_to_signal_quality(distance_m: float) -> str:
        """Human-readable signal quality."""
        if distance_m < 0:
            return "unknown"
        if distance_m <= 1:
            return "excellent"  # < 1m
        if distance_m <= 5:
            return "good"       # 1-5m
        if distance_m <= 15:
            return "fair"       # 5-15m
        if distance_m <= 30:
            return "weak"       # 15-30m
        return "very_weak"      # 30m+

    @staticmethod
    def rssi_to_percentage(rssi: int) -> int:
        """RSSI to 0-100% signal bar."""
        # Typical BLE range: -30 (close) to -100 (far)
        clamped = max(-100, min(-30, rssi))
        return int(((clamped + 100) / 70) * 100)


class MeshMap:
    """
    Real-time mesh network topology map.
    Tracks nodes, links, calculates positions, handles pulse animations.
    """

    def __init__(self, my_node_id: str = "self", my_name: str = "Я"):
        self.nodes: Dict[str, MapNode] = {}
        self.links: Dict[str, MapLink] = {}  # key = "nodeA:nodeB"
        self.pulses: List[PulseEvent] = []
        self.rssi_calc = RSSICalculator()

        # Add self node at center
        self.nodes[my_node_id] = MapNode(
            node_id=my_node_id, name=my_name,
            x=200.0, y=200.0, is_self=True,
            color="#7c5ce7",
        )
        self.my_id = my_node_id

    def add_peer(self, node_id: str, name: str, rssi: int = -70,
                 transport: str = "BLE") -> MapNode:
        """Add or update a peer device on the map."""
        distance = self.rssi_calc.rssi_to_distance(rssi)
        angle = self._hash_to_angle(node_id)

        # Position relative to self based on distance
        cx, cy = self.nodes[self.my_id].x, self.nodes[self.my_id].y
        scale = min(distance * 15, 180)  # scale for canvas
        x = cx + scale * math.cos(angle)
        y = cy + scale * math.sin(angle)

        color = self._id_to_color(node_id)

        node = MapNode(
            node_id=node_id, name=name,
            x=x, y=y, rssi=rssi,
            distance_m=distance,
            last_seen=time.time(),
            color=color,
        )
        self.nodes[node_id] = node

        # Create/update link
        link_key = self._link_key(self.my_id, node_id)
        self.links[link_key] = MapLink(
            node_a=self.my_id, node_b=node_id,
            rssi=rssi, transport=transport,
            active=True,
        )

        return node

    def add_link(self, node_a: str, node_b: str, rssi: int = -70,
                 transport: str = "BLE") -> Optional[MapLink]:
        """Add a link between any two nodes (multi-hop)."""
        if node_a not in self.nodes or node_b not in self.nodes:
            return None
        link_key = self._link_key(node_a, node_b)
        link = MapLink(
            node_a=node_a, node_b=node_b,
            rssi=rssi, transport=transport, active=True,
        )
        self.links[link_key] = link
        return link

    def remove_peer(self, node_id: str):
        """Remove a peer and its links."""
        self.nodes.pop(node_id, None)
        self.links = {k: v for k, v in self.links.items()
                      if node_id not in k}

    def trigger_pulse(self, source_id: str, target_id: str,
                      duration: float = 1.0, color: str = "#a29bfe") -> PulseEvent:
        """Start a pulse animation for message delivery."""
        pulse = PulseEvent(
            source_id=source_id, target_id=target_id,
            progress=0.0, started=time.time(),
            duration=duration, color=color,
        )
        self.pulses.append(pulse)

        # Mark node as pulsing
        if target_id in self.nodes:
            self.nodes[target_id].pulse_until = time.time() + duration

        # Update link last_message
        link_key = self._link_key(source_id, target_id)
        if link_key in self.links:
            self.links[link_key].last_message = time.time()

        return pulse

    def update_pulses(self) -> List[PulseEvent]:
        """Update all pulse animations, return active ones."""
        now = time.time()
        active = []
        for p in self.pulses:
            elapsed = now - p.started
            p.progress = min(1.0, elapsed / p.duration)
            if p.progress < 1.0:
                active.append(p)
        self.pulses = active
        return active

    def cleanup_stale(self, timeout: float = 60.0):
        """Remove nodes not seen for timeout seconds."""
        now = time.time()
        stale = [nid for nid, n in self.nodes.items()
                 if not n.is_self and now - n.last_seen > timeout]
        for nid in stale:
            self.remove_peer(nid)

    def get_topology(self) -> dict:
        """Get full map state for rendering."""
        return {
            "nodes": [
                {
                    "id": n.node_id, "name": n.name,
                    "x": n.x, "y": n.y,
                    "rssi": n.rssi,
                    "distance_m": n.distance_m,
                    "signal": self.rssi_calc.distance_to_signal_quality(n.distance_m),
                    "signal_pct": self.rssi_calc.rssi_to_percentage(n.rssi),
                    "is_self": n.is_self,
                    "is_online": n.is_online,
                    "color": n.color,
                    "pulsing": time.time() < n.pulse_until,
                }
                for n in self.nodes.values()
            ],
            "links": [
                {
                    "from": l.node_a, "to": l.node_b,
                    "rssi": l.rssi,
                    "transport": l.transport,
                    "active": l.active,
                    "recent_message": time.time() - l.last_message < 5 if l.last_message else False,
                }
                for l in self.links.values()
            ],
            "pulses": [
                {
                    "from": p.source_id, "to": p.target_id,
                    "progress": p.progress, "color": p.color,
                }
                for p in self.pulses
            ],
            "stats": {
                "total_nodes": len(self.nodes),
                "total_links": len(self.links),
                "active_pulses": len(self.pulses),
            },
        }

    def get_node_info(self, node_id: str) -> Optional[dict]:
        """Detailed info about a specific node."""
        n = self.nodes.get(node_id)
        if not n:
            return None
        links = [l for l in self.links.values()
                 if l.node_a == node_id or l.node_b == node_id]
        return {
            "id": n.node_id, "name": n.name,
            "distance_m": n.distance_m,
            "rssi": n.rssi,
            "signal_pct": self.rssi_calc.rssi_to_percentage(n.rssi),
            "quality": self.rssi_calc.distance_to_signal_quality(n.distance_m),
            "connections": len(links),
            "transports": list(set(l.transport for l in links)),
            "last_seen": n.last_seen,
            "is_online": n.is_online,
        }

    # ─── Internal helpers ───

    @staticmethod
    def _link_key(a: str, b: str) -> str:
        return ":".join(sorted([a, b]))

    @staticmethod
    def _hash_to_angle(node_id: str) -> float:
        h = int(hashlib.md5(node_id.encode()).hexdigest()[:8], 16)
        return (h % 360) * (math.pi / 180)

    @staticmethod
    def _id_to_color(node_id: str) -> str:
        colors = ["#e17055", "#00b894", "#0984e3", "#fdcb6e",
                  "#6c5ce7", "#ff7675", "#74b9ff", "#55efc4",
                  "#fab1a0", "#81ecec", "#a29bfe", "#ffeaa7"]
        h = int(hashlib.md5(node_id.encode()).hexdigest()[:4], 16)
        return colors[h % len(colors)]
