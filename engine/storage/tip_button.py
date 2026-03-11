"""
BridEngine Feature #61 — Tip Button
One-tap tipping under messages in channels. BridCoin micro-payments.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class TipStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"

@dataclass
class Tip:
    tip_id: str
    sender: str
    recipient: str
    amount: float
    message_id: str
    status: TipStatus = TipStatus.PENDING
    timestamp: float = field(default_factory=time.time)
    currency: str = "BRID"

class TipButton:
    def __init__(self):
        self._tips: Dict[str, Tip] = {}
        self._balances: Dict[str, float] = {}
        self._enabled = True
        self._min_tip = 0.001
        self._max_tip = 1000.0
        self._fee_rate = 0.01
        self._totals_by_msg: Dict[str, float] = {}
        self._totals_by_user: Dict[str, float] = {}
        self._counter = 0

    @property
    def tip_count(self) -> int:
        return len(self._tips)

    @property
    def enabled(self) -> bool:
        return self._enabled

    def enable(self): self._enabled = True
    def disable(self): self._enabled = False

    def set_balance(self, user_id: str, amount: float):
        self._balances[user_id] = amount

    def get_balance(self, user_id: str) -> float:
        return self._balances.get(user_id, 0.0)

    def tip(self, sender: str, recipient: str, amount: float, message_id: str) -> Optional[Tip]:
        if not self._enabled:
            return None
        if sender == recipient:
            return None
        if amount < self._min_tip or amount > self._max_tip:
            return None
        if self.get_balance(sender) < amount:
            return None
        self._counter += 1
        tid = hashlib.sha256(f"{sender}:{recipient}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        fee = amount * self._fee_rate
        net = amount - fee
        self._balances[sender] -= amount
        self._balances[recipient] = self._balances.get(recipient, 0.0) + net
        t = Tip(tip_id=tid, sender=sender, recipient=recipient, amount=amount, message_id=message_id, status=TipStatus.CONFIRMED)
        self._tips[tid] = t
        self._totals_by_msg[message_id] = self._totals_by_msg.get(message_id, 0.0) + amount
        self._totals_by_user[recipient] = self._totals_by_user.get(recipient, 0.0) + amount
        return t

    def get_tips_for_message(self, message_id: str) -> List[Tip]:
        return [t for t in self._tips.values() if t.message_id == message_id]

    def get_message_total(self, message_id: str) -> float:
        return self._totals_by_msg.get(message_id, 0.0)

    def get_user_tips_received(self, user_id: str) -> float:
        return self._totals_by_user.get(user_id, 0.0)

    def get_user_tips_sent(self, user_id: str) -> float:
        return sum(t.amount for t in self._tips.values() if t.sender == user_id)

    def leaderboard(self, limit: int = 10) -> List[tuple]:
        sorted_users = sorted(self._totals_by_user.items(), key=lambda x: x[1], reverse=True)
        return sorted_users[:limit]

    def get_history(self, user_id: str = None, limit: int = 50) -> List[Tip]:
        tips = list(self._tips.values())
        if user_id:
            tips = [t for t in tips if t.sender == user_id or t.recipient == user_id]
        return tips[-limit:]

    def stats(self) -> dict:
        total_amount = sum(t.amount for t in self._tips.values())
        return {
            'tips': self.tip_count,
            'total_amount': total_amount,
            'unique_senders': len(set(t.sender for t in self._tips.values())),
            'unique_recipients': len(set(t.recipient for t in self._tips.values())),
        }
