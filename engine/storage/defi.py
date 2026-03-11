"""
BridEngine Feature #64 — DeFi Mini Apps
Swap, stake, farm inside the messenger.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class DeFiAction(Enum):
    SWAP = "swap"
    STAKE = "stake"
    UNSTAKE = "unstake"
    FARM = "farm"
    CLAIM = "claim"

@dataclass
class SwapResult:
    swap_id: str
    from_token: str
    to_token: str
    amount_in: float
    amount_out: float
    rate: float
    fee: float
    timestamp: float = field(default_factory=time.time)

@dataclass
class StakePosition:
    stake_id: str
    user: str
    token: str
    amount: float
    apy: float
    staked_at: float = field(default_factory=time.time)
    rewards: float = 0.0

class DeFiEngine:
    def __init__(self):
        self._pools: Dict[str, Dict] = {}
        self._stakes: Dict[str, StakePosition] = {}
        self._swaps: List[SwapResult] = []
        self._balances: Dict[str, Dict[str, float]] = {}
        self._rates: Dict[str, float] = {"BRID": 1.0, "BTC": 50000.0, "ETH": 3000.0, "TON": 5.0, "SOL": 100.0}
        self._fee_rate = 0.003
        self._counter = 0

    def set_balance(self, user: str, token: str, amount: float):
        if user not in self._balances:
            self._balances[user] = {}
        self._balances[user][token] = amount

    def get_balance(self, user: str, token: str) -> float:
        return self._balances.get(user, {}).get(token, 0.0)

    def swap(self, user: str, from_token: str, to_token: str, amount: float) -> Optional[SwapResult]:
        if amount <= 0 or self.get_balance(user, from_token) < amount:
            return None
        if from_token not in self._rates or to_token not in self._rates:
            return None
        rate = self._rates[from_token] / self._rates[to_token]
        fee = amount * self._fee_rate
        net_in = amount - fee
        amount_out = net_in * rate
        self._balances[user][from_token] -= amount
        if to_token not in self._balances[user]:
            self._balances[user][to_token] = 0.0
        self._balances[user][to_token] += amount_out
        self._counter += 1
        sid = hashlib.sha256(f"swap:{user}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        result = SwapResult(sid, from_token, to_token, amount, amount_out, rate, fee)
        self._swaps.append(result)
        return result

    def stake(self, user: str, token: str, amount: float, apy: float = 12.0) -> Optional[StakePosition]:
        if amount <= 0 or self.get_balance(user, token) < amount:
            return None
        self._balances[user][token] -= amount
        self._counter += 1
        sid = hashlib.sha256(f"stake:{user}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        pos = StakePosition(stake_id=sid, user=user, token=token, amount=amount, apy=apy)
        self._stakes[sid] = pos
        return pos

    def unstake(self, stake_id: str) -> bool:
        pos = self._stakes.get(stake_id)
        if not pos:
            return False
        total = pos.amount + pos.rewards
        if pos.user not in self._balances:
            self._balances[pos.user] = {}
        self._balances[pos.user][pos.token] = self.get_balance(pos.user, pos.token) + total
        del self._stakes[stake_id]
        return True

    def calculate_rewards(self, stake_id: str) -> float:
        pos = self._stakes.get(stake_id)
        if not pos:
            return 0.0
        elapsed = time.time() - pos.staked_at
        annual = pos.amount * (pos.apy / 100.0)
        reward = annual * (elapsed / (365.25 * 86400))
        pos.rewards = reward
        return reward

    def claim_rewards(self, stake_id: str) -> float:
        reward = self.calculate_rewards(stake_id)
        pos = self._stakes.get(stake_id)
        if not pos or reward <= 0:
            return 0.0
        if pos.user not in self._balances:
            self._balances[pos.user] = {}
        self._balances[pos.user][pos.token] = self.get_balance(pos.user, pos.token) + reward
        pos.rewards = 0.0
        pos.staked_at = time.time()
        return reward

    def add_pool(self, token_a: str, token_b: str, liquidity: float = 0.0):
        key = f"{token_a}/{token_b}"
        self._pools[key] = {"token_a": token_a, "token_b": token_b, "liquidity": liquidity}

    def get_pools(self) -> List[Dict]:
        return list(self._pools.values())

    def get_rate(self, from_token: str, to_token: str) -> Optional[float]:
        if from_token in self._rates and to_token in self._rates:
            return self._rates[from_token] / self._rates[to_token]
        return None

    def get_user_stakes(self, user: str) -> List[StakePosition]:
        return [s for s in self._stakes.values() if s.user == user]

    def get_swap_history(self, limit: int = 50) -> List[SwapResult]:
        return self._swaps[-limit:]

    def stats(self) -> dict:
        return {
            'swaps': len(self._swaps),
            'stakes': len(self._stakes),
            'pools': len(self._pools),
            'volume': sum(s.amount_in for s in self._swaps),
        }
