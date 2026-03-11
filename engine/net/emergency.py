"""
BridEngine Feature #28 — Emergency Broadcast
One message to ALL mesh nodes in range. For disasters/SOS.
"""
import os, time, hashlib, struct
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set, Callable
from enum import Enum

class EmergencyType(Enum):
    SOS = "sos"
    FIRE = "fire"
    FLOOD = "flood"
    EARTHQUAKE = "earthquake"
    MEDICAL = "medical"
    POLICE = "police"
    CUSTOM = "custom"

class BroadcastPriority(Enum):
    NORMAL = 0
    URGENT = 1
    CRITICAL = 2
    LIFE_THREAT = 3

@dataclass
class EmergencyBroadcast:
    broadcast_id: str
    sender: bytes
    message: str
    emergency_type: EmergencyType
    priority: BroadcastPriority = BroadcastPriority.CRITICAL
    lat: float = 0.0
    lon: float = 0.0
    timestamp: float = field(default_factory=time.time)
    ttl_hops: int = 20
    hop_count: int = 0
    acks: int = 0
    reach: int = 0

    @property
    def has_location(self) -> bool:
        return self.lat != 0.0 or self.lon != 0.0

class EmergencySystem:
    MAX_ACTIVE = 100
    HEADER = b'\xE0\x50\x53'  # EMS

    def __init__(self, my_id: bytes):
        self._my_id = my_id
        self._broadcasts: Dict[str, EmergencyBroadcast] = {}
        self._seen: Set[str] = set()
        self._callbacks: List[Callable] = []
        self._sent_count = 0
        self._received_count = 0
        self._relayed_count = 0
        self._sos_active = False

    @property
    def active_broadcasts(self) -> int:
        return len(self._broadcasts)

    @property
    def sent_count(self) -> int:
        return self._sent_count

    @property
    def received_count(self) -> int:
        return self._received_count

    @property
    def sos_active(self) -> bool:
        return self._sos_active

    def on_emergency(self, cb: Callable):
        self._callbacks.append(cb)

    def broadcast(self, message: str, emergency_type: EmergencyType = EmergencyType.SOS,
                  priority: BroadcastPriority = BroadcastPriority.CRITICAL,
                  lat: float = 0.0, lon: float = 0.0) -> EmergencyBroadcast:
        bid = hashlib.sha256(self._my_id + message.encode() + os.urandom(8)).hexdigest()[:16]
        eb = EmergencyBroadcast(
            broadcast_id=bid, sender=self._my_id, message=message,
            emergency_type=emergency_type, priority=priority,
            lat=lat, lon=lon,
        )
        self._broadcasts[bid] = eb
        self._seen.add(bid)
        self._sent_count += 1
        if emergency_type == EmergencyType.SOS:
            self._sos_active = True
        for cb in self._callbacks:
            cb(eb)
        return eb

    def receive(self, broadcast: EmergencyBroadcast) -> bool:
        if broadcast.broadcast_id in self._seen:
            return False
        if broadcast.hop_count >= broadcast.ttl_hops:
            return False
        self._seen.add(broadcast.broadcast_id)
        self._broadcasts[broadcast.broadcast_id] = broadcast
        self._received_count += 1
        for cb in self._callbacks:
            cb(broadcast)
        return True

    def relay(self, broadcast_id: str) -> Optional[EmergencyBroadcast]:
        eb = self._broadcasts.get(broadcast_id)
        if not eb or eb.hop_count >= eb.ttl_hops:
            return None
        eb.hop_count += 1
        eb.reach += 1
        self._relayed_count += 1
        return eb

    def ack(self, broadcast_id: str) -> bool:
        eb = self._broadcasts.get(broadcast_id)
        if not eb:
            return False
        eb.acks += 1
        return True

    def cancel_sos(self) -> bool:
        self._sos_active = False
        return True

    def get_active(self, emergency_type: Optional[EmergencyType] = None) -> List[EmergencyBroadcast]:
        result = list(self._broadcasts.values())
        if emergency_type:
            result = [b for b in result if b.emergency_type == emergency_type]
        result.sort(key=lambda b: b.priority.value, reverse=True)
        return result

    def get_nearby(self, lat: float, lon: float, radius_km: float = 10.0) -> List[EmergencyBroadcast]:
        import math
        result = []
        for b in self._broadcasts.values():
            if not b.has_location:
                continue
            R = 6371
            dlat = math.radians(b.lat - lat)
            dlon = math.radians(b.lon - lon)
            a = math.sin(dlat/2)**2 + math.cos(math.radians(lat)) * math.cos(math.radians(b.lat)) * math.sin(dlon/2)**2
            d = R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            if d <= radius_km:
                result.append(b)
        return result

    def stats(self) -> dict:
        return {
            'active': self.active_broadcasts,
            'sent': self._sent_count,
            'received': self._received_count,
            'relayed': self._relayed_count,
            'sos': self._sos_active,
        }
