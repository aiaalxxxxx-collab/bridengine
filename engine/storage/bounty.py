"""
BridEngine Feature #67 — Bounty Board
Post tasks with rewards. Auto-payout on completion.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class BountyState(Enum):
    OPEN = "open"
    CLAIMED = "claimed"
    SUBMITTED = "submitted"
    COMPLETED = "completed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

@dataclass
class Bounty:
    bounty_id: str
    creator: str
    title: str
    description: str
    reward: float
    state: BountyState = BountyState.OPEN
    claimant: str = ""
    submission: str = ""
    created: float = field(default_factory=time.time)
    deadline: float = 0.0
    tags: List[str] = field(default_factory=list)

class BountyBoard:
    def __init__(self):
        self._bounties: Dict[str, Bounty] = {}
        self._balances: Dict[str, float] = {}
        self._locked: Dict[str, float] = {}
        self._completed_count = 0
        self._total_paid = 0.0
        self._counter = 0

    @property
    def bounty_count(self) -> int:
        return len(self._bounties)

    @property
    def open_count(self) -> int:
        return sum(1 for b in self._bounties.values() if b.state == BountyState.OPEN)

    def set_balance(self, user: str, amount: float):
        self._balances[user] = amount

    def create(self, creator: str, title: str, description: str, reward: float,
               deadline_hours: float = 168, tags: List[str] = None) -> Optional[Bounty]:
        if reward <= 0 or self._balances.get(creator, 0) < reward:
            return None
        self._counter += 1
        bid = hashlib.sha256(f"bounty:{creator}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        b = Bounty(bounty_id=bid, creator=creator, title=title, description=description,
                   reward=reward, deadline=time.time() + deadline_hours * 3600, tags=tags or [])
        self._bounties[bid] = b
        self._balances[creator] -= reward
        self._locked[bid] = reward
        return b

    def claim(self, bounty_id: str, user: str) -> bool:
        b = self._bounties.get(bounty_id)
        if not b or b.state != BountyState.OPEN:
            return False
        if user == b.creator:
            return False
        b.claimant = user
        b.state = BountyState.CLAIMED
        return True

    def submit(self, bounty_id: str, user: str, submission: str) -> bool:
        b = self._bounties.get(bounty_id)
        if not b or b.state != BountyState.CLAIMED or b.claimant != user:
            return False
        b.submission = submission
        b.state = BountyState.SUBMITTED
        return True

    def approve(self, bounty_id: str, approver: str) -> bool:
        b = self._bounties.get(bounty_id)
        if not b or b.state != BountyState.SUBMITTED or approver != b.creator:
            return False
        reward = self._locked.pop(bounty_id, 0)
        self._balances[b.claimant] = self._balances.get(b.claimant, 0.0) + reward
        b.state = BountyState.COMPLETED
        self._completed_count += 1
        self._total_paid += reward
        return True

    def cancel(self, bounty_id: str, user: str) -> bool:
        b = self._bounties.get(bounty_id)
        if not b or user != b.creator or b.state not in (BountyState.OPEN,):
            return False
        reward = self._locked.pop(bounty_id, 0)
        self._balances[b.creator] = self._balances.get(b.creator, 0.0) + reward
        b.state = BountyState.CANCELLED
        return True

    def search(self, tag: str = None, state: BountyState = None) -> List[Bounty]:
        results = list(self._bounties.values())
        if tag:
            results = [b for b in results if tag in b.tags]
        if state:
            results = [b for b in results if b.state == state]
        return results

    def get_bounty(self, bounty_id: str) -> Optional[Bounty]:
        return self._bounties.get(bounty_id)

    def get_user_bounties(self, user: str) -> List[Bounty]:
        return [b for b in self._bounties.values() if b.creator == user or b.claimant == user]

    def stats(self) -> dict:
        return {
            'total': self.bounty_count,
            'open': self.open_count,
            'completed': self._completed_count,
            'total_paid': self._total_paid,
        }
