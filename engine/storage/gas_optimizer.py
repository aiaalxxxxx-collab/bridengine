"""
BridEngine Feature #69 — Gas Fee Optimizer
Pick cheapest chain/time for transactions. Multi-chain aware.
"""
import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

@dataclass
class GasFee:
    chain: str
    gas_price: float
    estimated_fee: float
    speed: str = "normal"
    timestamp: float = field(default_factory=time.time)

@dataclass
class GasRecommendation:
    best_chain: str
    best_fee: float
    alternatives: List[GasFee] = field(default_factory=list)
    savings_pct: float = 0.0

class GasFeeOptimizer:
    def __init__(self):
        self._chains: Dict[str, Dict] = {
            "ETH": {"base_gas": 21000, "price": 30.0, "multiplier": 1e-9},
            "BSC": {"base_gas": 21000, "price": 5.0, "multiplier": 1e-9},
            "SOL": {"base_gas": 1, "price": 0.000005, "multiplier": 1.0},
            "TON": {"base_gas": 1, "price": 0.01, "multiplier": 1.0},
            "MATIC": {"base_gas": 21000, "price": 100.0, "multiplier": 1e-9},
        }
        self._history: List[GasFee] = []
        self._alerts: Dict[str, float] = {}
        self._speed_multipliers = {"slow": 0.8, "normal": 1.0, "fast": 1.5, "instant": 2.0}

    @property
    def supported_chains(self) -> List[str]:
        return list(self._chains.keys())

    def get_fee(self, chain: str, speed: str = "normal") -> Optional[GasFee]:
        info = self._chains.get(chain)
        if not info:
            return None
        mult = self._speed_multipliers.get(speed, 1.0)
        fee = info["base_gas"] * info["price"] * info["multiplier"] * mult
        gf = GasFee(chain=chain, gas_price=info["price"] * mult, estimated_fee=fee, speed=speed)
        self._history.append(gf)
        return gf

    def get_all_fees(self, speed: str = "normal") -> List[GasFee]:
        return [self.get_fee(c, speed) for c in self._chains]

    def recommend(self, speed: str = "normal") -> GasRecommendation:
        fees = self.get_all_fees(speed)
        fees.sort(key=lambda f: f.estimated_fee)
        best = fees[0]
        worst = fees[-1]
        savings = ((worst.estimated_fee - best.estimated_fee) / worst.estimated_fee * 100) if worst.estimated_fee > 0 else 0
        return GasRecommendation(
            best_chain=best.chain, best_fee=best.estimated_fee,
            alternatives=fees[1:], savings_pct=round(savings, 1)
        )

    def set_gas_price(self, chain: str, price: float):
        if chain in self._chains:
            self._chains[chain]["price"] = price

    def add_chain(self, chain: str, base_gas: int, price: float, multiplier: float = 1e-9):
        self._chains[chain] = {"base_gas": base_gas, "price": price, "multiplier": multiplier}

    def set_alert(self, chain: str, max_fee: float):
        self._alerts[chain] = max_fee

    def check_alerts(self) -> List[str]:
        triggered = []
        for chain, max_fee in self._alerts.items():
            fee = self.get_fee(chain)
            if fee and fee.estimated_fee <= max_fee:
                triggered.append(chain)
        return triggered

    def get_history(self, chain: str = None, limit: int = 50) -> List[GasFee]:
        h = self._history
        if chain:
            h = [f for f in h if f.chain == chain]
        return h[-limit:]

    def avg_fee(self, chain: str) -> float:
        fees = [f.estimated_fee for f in self._history if f.chain == chain]
        return sum(fees) / len(fees) if fees else 0.0

    def stats(self) -> dict:
        return {
            'chains': len(self._chains),
            'queries': len(self._history),
            'alerts': len(self._alerts),
        }
