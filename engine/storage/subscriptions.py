"""
BridEngine Feature #66 — Subscription Channels
Paid channel subscriptions with crypto payments.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class SubTier(Enum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    VIP = "vip"

class SubState(Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    TRIAL = "trial"

@dataclass
class Subscription:
    sub_id: str
    user: str
    channel_id: str
    tier: SubTier
    state: SubState = SubState.ACTIVE
    price: float = 0.0
    started: float = field(default_factory=time.time)
    expires: float = 0.0
    auto_renew: bool = True

@dataclass
class ChannelPlan:
    channel_id: str
    tiers: Dict[str, float] = field(default_factory=dict)
    trial_days: int = 0
    owner: str = ""

class SubscriptionService:
    def __init__(self):
        self._plans: Dict[str, ChannelPlan] = {}
        self._subs: Dict[str, Subscription] = {}
        self._balances: Dict[str, float] = {}
        self._revenue: Dict[str, float] = {}

    @property
    def sub_count(self) -> int:
        return len(self._subs)

    @property
    def active_subs(self) -> int:
        return sum(1 for s in self._subs.values() if s.state == SubState.ACTIVE)

    def set_balance(self, user: str, amount: float):
        self._balances[user] = amount

    def create_plan(self, channel_id: str, owner: str, tiers: Dict[str, float], trial_days: int = 0) -> ChannelPlan:
        plan = ChannelPlan(channel_id=channel_id, tiers=tiers, trial_days=trial_days, owner=owner)
        self._plans[channel_id] = plan
        return plan

    def subscribe(self, user: str, channel_id: str, tier: SubTier) -> Optional[Subscription]:
        plan = self._plans.get(channel_id)
        if not plan:
            return None
        price = plan.tiers.get(tier.value, 0.0)
        if price > 0 and self._balances.get(user, 0) < price:
            return None
        if price > 0:
            self._balances[user] -= price
            self._revenue[channel_id] = self._revenue.get(channel_id, 0.0) + price
        sid = hashlib.sha256(f"sub:{user}:{channel_id}:{time.time()}".encode()).hexdigest()[:12]
        state = SubState.TRIAL if plan.trial_days > 0 and price == 0 else SubState.ACTIVE
        expires = time.time() + (plan.trial_days if state == SubState.TRIAL else 30) * 86400
        sub = Subscription(sid, user, channel_id, tier, state, price, expires=expires)
        self._subs[sid] = sub
        return sub

    def cancel(self, sub_id: str) -> bool:
        sub = self._subs.get(sub_id)
        if not sub or sub.state not in (SubState.ACTIVE, SubState.TRIAL):
            return False
        sub.state = SubState.CANCELLED
        sub.auto_renew = False
        return True

    def is_subscribed(self, user: str, channel_id: str) -> bool:
        for s in self._subs.values():
            if s.user == user and s.channel_id == channel_id and s.state in (SubState.ACTIVE, SubState.TRIAL):
                return True
        return False

    def get_tier(self, user: str, channel_id: str) -> SubTier:
        for s in self._subs.values():
            if s.user == user and s.channel_id == channel_id and s.state in (SubState.ACTIVE, SubState.TRIAL):
                return s.tier
        return SubTier.FREE

    def get_subscribers(self, channel_id: str) -> List[Subscription]:
        return [s for s in self._subs.values() if s.channel_id == channel_id
                and s.state in (SubState.ACTIVE, SubState.TRIAL)]

    def get_user_subs(self, user: str) -> List[Subscription]:
        return [s for s in self._subs.values() if s.user == user]

    def get_revenue(self, channel_id: str) -> float:
        return self._revenue.get(channel_id, 0.0)

    def get_plan(self, channel_id: str) -> Optional[ChannelPlan]:
        return self._plans.get(channel_id)

    def stats(self) -> dict:
        return {
            'plans': len(self._plans),
            'subs': self.sub_count,
            'active': self.active_subs,
            'revenue': sum(self._revenue.values()),
        }
