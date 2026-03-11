"""
BridEngine Feature #62 — Crypto Escrow
Safe P2P trades. Funds locked until both parties confirm.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class EscrowState(Enum):
    CREATED = "created"
    FUNDED = "funded"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    REFUNDED = "refunded"
    EXPIRED = "expired"

@dataclass
class EscrowDeal:
    deal_id: str
    buyer: str
    seller: str
    amount: float
    description: str
    state: EscrowState = EscrowState.CREATED
    created: float = field(default_factory=time.time)
    expires: float = 0.0
    buyer_confirmed: bool = False
    seller_confirmed: bool = False
    dispute_reason: str = ""
    currency: str = "BRID"

class EscrowService:
    def __init__(self):
        self._deals: Dict[str, EscrowDeal] = {}
        self._balances: Dict[str, float] = {}
        self._locked: Dict[str, float] = {}
        self._fee_rate = 0.02
        self._arbitrators: set = set()
        self._total_volume = 0.0

    @property
    def deal_count(self) -> int:
        return len(self._deals)

    @property
    def active_deals(self) -> int:
        return sum(1 for d in self._deals.values()
                   if d.state in (EscrowState.CREATED, EscrowState.FUNDED, EscrowState.DELIVERED))

    def set_balance(self, user: str, amount: float):
        self._balances[user] = amount

    def get_balance(self, user: str) -> float:
        return self._balances.get(user, 0.0)

    def add_arbitrator(self, user: str):
        self._arbitrators.add(user)

    def create_deal(self, buyer: str, seller: str, amount: float,
                    description: str, ttl_hours: float = 72) -> Optional[EscrowDeal]:
        if buyer == seller or amount <= 0:
            return None
        did = hashlib.sha256(f"{buyer}:{seller}:{time.time()}".encode()).hexdigest()[:12]
        deal = EscrowDeal(
            deal_id=did, buyer=buyer, seller=seller, amount=amount,
            description=description, expires=time.time() + ttl_hours * 3600
        )
        self._deals[did] = deal
        return deal

    def fund(self, deal_id: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state != EscrowState.CREATED:
            return False
        if self.get_balance(d.buyer) < d.amount:
            return False
        self._balances[d.buyer] -= d.amount
        self._locked[deal_id] = d.amount
        d.state = EscrowState.FUNDED
        return True

    def mark_delivered(self, deal_id: str, by: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state != EscrowState.FUNDED:
            return False
        if by != d.seller:
            return False
        d.state = EscrowState.DELIVERED
        d.seller_confirmed = True
        return True

    def confirm(self, deal_id: str, by: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state != EscrowState.DELIVERED:
            return False
        if by != d.buyer:
            return False
        d.buyer_confirmed = True
        fee = d.amount * self._fee_rate
        net = d.amount - fee
        self._balances[d.seller] = self._balances.get(d.seller, 0.0) + net
        self._locked.pop(deal_id, None)
        d.state = EscrowState.COMPLETED
        self._total_volume += d.amount
        return True

    def dispute(self, deal_id: str, by: str, reason: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state not in (EscrowState.FUNDED, EscrowState.DELIVERED):
            return False
        if by not in (d.buyer, d.seller):
            return False
        d.state = EscrowState.DISPUTED
        d.dispute_reason = reason
        return True

    def resolve_dispute(self, deal_id: str, winner: str, arbitrator: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state != EscrowState.DISPUTED:
            return False
        if arbitrator not in self._arbitrators:
            return False
        amount = self._locked.pop(deal_id, 0)
        self._balances[winner] = self._balances.get(winner, 0.0) + amount
        d.state = EscrowState.COMPLETED
        return True

    def refund(self, deal_id: str) -> bool:
        d = self._deals.get(deal_id)
        if not d or d.state not in (EscrowState.FUNDED, EscrowState.DISPUTED):
            return False
        amount = self._locked.pop(deal_id, 0)
        self._balances[d.buyer] = self._balances.get(d.buyer, 0.0) + amount
        d.state = EscrowState.REFUNDED
        return True

    def get_deal(self, deal_id: str) -> Optional[EscrowDeal]:
        return self._deals.get(deal_id)

    def get_user_deals(self, user: str) -> List[EscrowDeal]:
        return [d for d in self._deals.values() if user in (d.buyer, d.seller)]

    def stats(self) -> dict:
        return {
            'deals': self.deal_count,
            'active': self.active_deals,
            'volume': self._total_volume,
            'locked': sum(self._locked.values()),
        }
