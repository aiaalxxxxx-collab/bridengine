"""Boss 57: BRIDNET PREMIUM."""
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

@dataclass
class PremiumPlan:
    name: str
    price: float = 3.99
    currency: str = "USD"
    features: List[str] = field(default_factory=list)

@dataclass
class PremiumUser:
    user_id: int
    plan: str = "premium"
    started: float = field(default_factory=time.time)
    expires: float = 0.0
    is_gift: bool = False

    @property
    def is_active(self) -> bool:
        return self.expires == 0 or time.time() < self.expires

PREMIUM_FEATURES = [
    "8GB upload", "animated_avatar", "premium_badge",
    "voice_to_text", "realtime_translate", "no_ads",
    "extended_reactions", "doubled_limits"
]

class PremiumSystem:
    def __init__(self):
        self._users: Dict[int, PremiumUser] = {}
        self._plan = PremiumPlan(name="BridNet Premium", price=3.99, features=PREMIUM_FEATURES)

    def subscribe(self, user_id: int, duration_days: int = 30) -> PremiumUser:
        pu = PremiumUser(user_id=user_id, expires=time.time() + duration_days * 86400)
        self._users[user_id] = pu
        return pu

    def gift(self, from_id: int, to_id: int, duration_days: int = 30) -> PremiumUser:
        pu = PremiumUser(user_id=to_id, expires=time.time() + duration_days * 86400, is_gift=True)
        self._users[to_id] = pu
        return pu

    def is_premium(self, user_id: int) -> bool:
        pu = self._users.get(user_id)
        return pu is not None and pu.is_active

    def has_feature(self, user_id: int, feature: str) -> bool:
        return self.is_premium(user_id) and feature in self._plan.features

    def cancel(self, user_id: int):
        self._users.pop(user_id, None)

    @property
    def subscriber_count(self) -> int:
        return sum(1 for u in self._users.values() if u.is_active)

    @property
    def plan(self) -> PremiumPlan:
        return self._plan
