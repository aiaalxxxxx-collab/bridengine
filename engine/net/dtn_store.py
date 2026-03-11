"""
BridEngine Feature #24 — Store-and-Forward DTN
Messages live in network up to 7 days until they find the recipient.
"""
import os, time, hashlib, struct
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set
from enum import Enum

class DTNPriority(Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2
    EMERGENCY = 3

@dataclass
class DTNBundle:
    bundle_id: str
    source: bytes
    destination: bytes
    payload: bytes
    created: float = field(default_factory=time.time)
    ttl_hours: float = 168.0  # 7 days
    priority: DTNPriority = DTNPriority.NORMAL
    hop_count: int = 0
    max_hops: int = 50
    delivered: bool = False
    delivery_time: float = 0.0

    @property
    def is_expired(self) -> bool:
        return time.time() > self.created + (self.ttl_hours * 3600)

    @property
    def age_hours(self) -> float:
        return (time.time() - self.created) / 3600

    @property
    def remaining_hours(self) -> float:
        r = self.ttl_hours - self.age_hours
        return max(0.0, r)

    @property
    def size(self) -> int:
        return len(self.payload)

class DTNStore:
    MAX_STORE_SIZE = 50 * 1024 * 1024  # 50MB

    def __init__(self, my_id: bytes, max_bundles: int = 10000):
        self._my_id = my_id
        self._bundles: Dict[str, DTNBundle] = {}
        self._delivered: Set[str] = set()
        self._max_bundles = max_bundles
        self._total_stored = 0
        self._total_delivered = 0
        self._total_expired = 0
        self._forwarded = 0

    @property
    def bundle_count(self) -> int:
        return len(self._bundles)

    @property
    def total_stored(self) -> int:
        return self._total_stored

    @property
    def total_delivered(self) -> int:
        return self._total_delivered

    @property
    def total_expired(self) -> int:
        return self._total_expired

    @property
    def store_size_bytes(self) -> int:
        return sum(b.size for b in self._bundles.values())

    def store(self, bundle: DTNBundle) -> bool:
        if bundle.bundle_id in self._bundles or bundle.bundle_id in self._delivered:
            return False
        if bundle.is_expired:
            self._total_expired += 1
            return False
        if len(self._bundles) >= self._max_bundles:
            self._evict()
        self._bundles[bundle.bundle_id] = bundle
        self._total_stored += 1
        return True

    def create_bundle(self, dest: bytes, payload: bytes,
                      ttl_hours: float = 168.0,
                      priority: DTNPriority = DTNPriority.NORMAL) -> DTNBundle:
        bid = hashlib.sha256(self._my_id + dest + os.urandom(16)).hexdigest()[:24]
        bundle = DTNBundle(
            bundle_id=bid, source=self._my_id, destination=dest,
            payload=payload, ttl_hours=ttl_hours, priority=priority,
        )
        self.store(bundle)
        return bundle

    def get(self, bundle_id: str) -> Optional[DTNBundle]:
        return self._bundles.get(bundle_id)

    def check_delivery(self, peer_id: bytes) -> List[DTNBundle]:
        deliverable = []
        for b in list(self._bundles.values()):
            if b.destination == peer_id and not b.delivered:
                b.delivered = True
                b.delivery_time = time.time()
                deliverable.append(b)
                self._total_delivered += 1
                self._delivered.add(b.bundle_id)
        return deliverable

    def get_forwardable(self, exclude_dest: bytes = None) -> List[DTNBundle]:
        result = []
        for b in self._bundles.values():
            if b.is_expired or b.delivered:
                continue
            if b.hop_count >= b.max_hops:
                continue
            if exclude_dest and b.destination == exclude_dest:
                continue
            result.append(b)
        result.sort(key=lambda x: x.priority.value, reverse=True)
        return result

    def forward(self, bundle_id: str) -> Optional[DTNBundle]:
        b = self._bundles.get(bundle_id)
        if not b or b.is_expired or b.delivered:
            return None
        b.hop_count += 1
        self._forwarded += 1
        return b

    def cleanup_expired(self) -> int:
        expired = [bid for bid, b in self._bundles.items() if b.is_expired]
        for bid in expired:
            del self._bundles[bid]
        self._total_expired += len(expired)
        return len(expired)

    def _evict(self):
        if not self._bundles:
            return
        lowest = min(self._bundles.values(),
                     key=lambda b: (b.priority.value, -b.age_hours))
        del self._bundles[lowest.bundle_id]

    def stats(self) -> dict:
        return {
            'bundles': self.bundle_count,
            'stored': self._total_stored,
            'delivered': self._total_delivered,
            'expired': self._total_expired,
            'forwarded': self._forwarded,
            'size_bytes': self.store_size_bytes,
        }

    def list_bundles(self, limit: int = 50) -> List[DTNBundle]:
        bundles = sorted(self._bundles.values(),
                        key=lambda b: b.priority.value, reverse=True)
        return bundles[:limit]
