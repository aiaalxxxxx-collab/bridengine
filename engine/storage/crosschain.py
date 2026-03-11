"""
BridEngine Feature #70 — Cross-Chain Swap
BTC→ETH→TON inside chat. No exchange needed.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class SwapState(Enum):
    INITIATED = "initiated"
    LOCKED = "locked"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

@dataclass
class CrossChainSwap:
    swap_id: str
    user: str
    from_chain: str
    to_chain: str
    from_amount: float
    to_amount: float
    rate: float
    state: SwapState = SwapState.INITIATED
    fee: float = 0.0
    hash_lock: str = ""
    created: float = field(default_factory=time.time)
    completed_at: float = 0.0

class CrossChainBridge:
    def __init__(self):
        self._rates = {
            ("BTC", "ETH"): 16.67, ("ETH", "BTC"): 0.06,
            ("BTC", "TON"): 10000.0, ("TON", "BTC"): 0.0001,
            ("ETH", "TON"): 600.0, ("TON", "ETH"): 0.00167,
            ("BTC", "SOL"): 500.0, ("SOL", "BTC"): 0.002,
            ("ETH", "SOL"): 30.0, ("SOL", "ETH"): 0.033,
            ("TON", "SOL"): 0.05, ("SOL", "TON"): 20.0,
            ("BTC", "BRID"): 50000.0, ("BRID", "BTC"): 0.00002,
            ("ETH", "BRID"): 3000.0, ("BRID", "ETH"): 0.000333,
        }
        self._swaps: Dict[str, CrossChainSwap] = {}
        self._balances: Dict[str, Dict[str, float]] = {}
        self._fee_rate = 0.005
        self._total_volume = 0.0
        self._counter = 0

    @property
    def swap_count(self) -> int:
        return len(self._swaps)

    def set_balance(self, user: str, chain: str, amount: float):
        if user not in self._balances:
            self._balances[user] = {}
        self._balances[user][chain] = amount

    def get_balance(self, user: str, chain: str) -> float:
        return self._balances.get(user, {}).get(chain, 0.0)

    def get_rate(self, from_chain: str, to_chain: str) -> Optional[float]:
        return self._rates.get((from_chain, to_chain))

    def estimate(self, from_chain: str, to_chain: str, amount: float) -> Optional[Dict]:
        rate = self.get_rate(from_chain, to_chain)
        if not rate or amount <= 0:
            return None
        fee = amount * self._fee_rate
        net = amount - fee
        out = net * rate
        return {"from": from_chain, "to": to_chain, "in": amount, "out": round(out, 8),
                "fee": fee, "rate": rate}

    def swap(self, user: str, from_chain: str, to_chain: str, amount: float) -> Optional[CrossChainSwap]:
        rate = self.get_rate(from_chain, to_chain)
        if not rate or amount <= 0:
            return None
        if self.get_balance(user, from_chain) < amount:
            return None
        fee = amount * self._fee_rate
        net = amount - fee
        out = net * rate
        self._balances[user][from_chain] -= amount
        if to_chain not in self._balances[user]:
            self._balances[user][to_chain] = 0.0
        self._balances[user][to_chain] += out
        self._counter += 1
        sid = hashlib.sha256(f"swap:{user}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        hlock = hashlib.sha256(f"lock:{sid}".encode()).hexdigest()[:16]
        s = CrossChainSwap(
            swap_id=sid, user=user, from_chain=from_chain, to_chain=to_chain,
            from_amount=amount, to_amount=out, rate=rate, fee=fee,
            hash_lock=hlock, state=SwapState.COMPLETED, completed_at=time.time()
        )
        self._swaps[sid] = s
        self._total_volume += amount
        return s

    def get_swap(self, swap_id: str) -> Optional[CrossChainSwap]:
        return self._swaps.get(swap_id)

    def get_user_swaps(self, user: str, limit: int = 50) -> List[CrossChainSwap]:
        swaps = [s for s in self._swaps.values() if s.user == user]
        return swaps[-limit:]

    def supported_pairs(self) -> List[tuple]:
        return list(self._rates.keys())

    def set_rate(self, from_chain: str, to_chain: str, rate: float):
        self._rates[(from_chain, to_chain)] = rate

    def stats(self) -> dict:
        return {
            'swaps': self.swap_count,
            'pairs': len(self._rates),
            'volume': self._total_volume,
        }
