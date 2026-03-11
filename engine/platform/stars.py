"""Boss 43: BRIDSTARS."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

class StarError(Exception): pass

class StarAction(Enum):
    PURCHASE = "purchase"
    SEND = "send"
    RECEIVE = "receive"
    REACTION = "reaction"
    CONTENT = "content"

@dataclass
class StarTransaction:
    action: StarAction
    amount: int
    user_id: int
    target_id: int = 0
    description: str = ""
    timestamp: float = field(default_factory=time.time)

class StarBalance:
    def __init__(self, user_id: int, initial: int = 0):
        self.user_id = user_id
        self._balance = initial
        self._history: List[StarTransaction] = []

    @property
    def balance(self) -> int:
        return self._balance

    def add(self, amount: int, action: StarAction, target_id: int = 0, desc: str = ""):
        self._balance += amount
        self._history.append(StarTransaction(action, amount, self.user_id, target_id, desc))

    def spend(self, amount: int, action: StarAction, target_id: int = 0, desc: str = "") -> bool:
        if self._balance < amount:
            return False
        self._balance -= amount
        self._history.append(StarTransaction(action, -amount, self.user_id, target_id, desc))
        return True

    @property
    def history(self) -> List[StarTransaction]:
        return list(self._history)

    @property
    def total_earned(self) -> int:
        return sum(t.amount for t in self._history if t.amount > 0)

    @property
    def total_spent(self) -> int:
        return abs(sum(t.amount for t in self._history if t.amount < 0))

class StarSystem:
    def __init__(self, creator_share: float = 0.85):
        self.creator_share = creator_share
        self._balances: Dict[int, StarBalance] = {}

    def get_or_create(self, user_id: int) -> StarBalance:
        if user_id not in self._balances:
            self._balances[user_id] = StarBalance(user_id)
        return self._balances[user_id]

    def purchase_stars(self, user_id: int, amount: int):
        b = self.get_or_create(user_id)
        b.add(amount, StarAction.PURCHASE, desc=f"Purchased {amount} Stars")

    def send_stars(self, from_id: int, to_id: int, amount: int, desc: str = "") -> bool:
        sender = self.get_or_create(from_id)
        receiver = self.get_or_create(to_id)
        if not sender.spend(amount, StarAction.SEND, to_id, desc):
            return False
        creator_amount = int(amount * self.creator_share)
        receiver.add(creator_amount, StarAction.RECEIVE, from_id, desc)
        return True

    def paid_reaction(self, user_id: int, content_owner: int, amount: int = 1) -> bool:
        return self.send_stars(user_id, content_owner, amount, "Paid reaction")

    @property
    def user_count(self) -> int:
        return len(self._balances)
