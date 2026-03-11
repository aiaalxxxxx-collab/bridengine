"""
BridEngine Feature #30 — Auto-Relay Incentives
BridCoin rewards for relaying other people's messages through your node.
"""
import os, time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class RewardType(Enum):
    RELAY = "relay"
    STORE = "store"
    SEED = "seed"
    EMERGENCY_RELAY = "emergency_relay"
    UPTIME = "uptime"

@dataclass
class RewardEntry:
    reward_id: str
    node_id: bytes
    reward_type: RewardType
    amount: float
    timestamp: float = field(default_factory=time.time)
    details: str = ""

@dataclass
class NodeStats:
    node_id: bytes
    total_earned: float = 0.0
    messages_relayed: int = 0
    bytes_relayed: int = 0
    uptime_hours: float = 0.0
    reliability: float = 1.0
    level: int = 1

    @property
    def level_name(self) -> str:
        names = {1: "Relay Rookie", 2: "Mesh Helper", 3: "Signal Booster",
                 4: "Network Guardian", 5: "Mesh Legend"}
        return names.get(self.level, f"Level {self.level}")

class RelayRewards:
    RATES = {
        RewardType.RELAY: 0.001,
        RewardType.STORE: 0.005,
        RewardType.SEED: 0.01,
        RewardType.EMERGENCY_RELAY: 0.05,
        RewardType.UPTIME: 0.0001,
    }
    LEVEL_THRESHOLDS = [0, 10, 50, 200, 1000]

    def __init__(self, my_id: bytes):
        self._my_id = my_id
        self._my_stats = NodeStats(node_id=my_id)
        self._ledger: List[RewardEntry] = []
        self._peers: Dict[bytes, NodeStats] = {}
        self._total_distributed = 0.0

    @property
    def balance(self) -> float:
        return self._my_stats.total_earned

    @property
    def level(self) -> int:
        return self._my_stats.level

    @property
    def level_name(self) -> str:
        return self._my_stats.level_name

    @property
    def messages_relayed(self) -> int:
        return self._my_stats.messages_relayed

    def record_relay(self, msg_size: int, is_emergency: bool = False) -> RewardEntry:
        rtype = RewardType.EMERGENCY_RELAY if is_emergency else RewardType.RELAY
        amount = self.RATES[rtype] * (msg_size / 1024)  # per KB
        reward = RewardEntry(
            reward_id=hashlib.sha256(os.urandom(16)).hexdigest()[:12],
            node_id=self._my_id, reward_type=rtype,
            amount=round(amount, 6), details=f"{msg_size}B relayed",
        )
        self._ledger.append(reward)
        self._my_stats.total_earned += amount
        self._my_stats.messages_relayed += 1
        self._my_stats.bytes_relayed += msg_size
        self._total_distributed += amount
        self._update_level()
        return reward

    def record_store(self, bundle_size: int, hours_stored: float) -> RewardEntry:
        amount = self.RATES[RewardType.STORE] * hours_stored * (bundle_size / 1024)
        reward = RewardEntry(
            reward_id=hashlib.sha256(os.urandom(16)).hexdigest()[:12],
            node_id=self._my_id, reward_type=RewardType.STORE,
            amount=round(amount, 6),
            details=f"{bundle_size}B stored {hours_stored:.1f}h",
        )
        self._ledger.append(reward)
        self._my_stats.total_earned += amount
        self._total_distributed += amount
        self._update_level()
        return reward

    def record_uptime(self, hours: float) -> RewardEntry:
        amount = self.RATES[RewardType.UPTIME] * hours
        reward = RewardEntry(
            reward_id=hashlib.sha256(os.urandom(16)).hexdigest()[:12],
            node_id=self._my_id, reward_type=RewardType.UPTIME,
            amount=round(amount, 6), details=f"{hours:.1f}h uptime",
        )
        self._ledger.append(reward)
        self._my_stats.total_earned += amount
        self._my_stats.uptime_hours += hours
        self._total_distributed += amount
        self._update_level()
        return reward

    def _update_level(self):
        earned = self._my_stats.total_earned
        for i, threshold in enumerate(self.LEVEL_THRESHOLDS):
            if earned >= threshold:
                self._my_stats.level = i + 1

    def get_ledger(self, limit: int = 50) -> List[RewardEntry]:
        return self._ledger[-limit:]

    def get_stats(self) -> NodeStats:
        return self._my_stats

    def register_peer(self, peer_id: bytes):
        if peer_id not in self._peers:
            self._peers[peer_id] = NodeStats(node_id=peer_id)

    def get_peer_stats(self, peer_id: bytes) -> Optional[NodeStats]:
        return self._peers.get(peer_id)

    @property
    def total_distributed(self) -> float:
        return round(self._total_distributed, 6)

    @property
    def peer_count(self) -> int:
        return len(self._peers)

    def leaderboard(self, limit: int = 10) -> List[NodeStats]:
        all_nodes = [self._my_stats] + list(self._peers.values())
        all_nodes.sort(key=lambda n: n.total_earned, reverse=True)
        return all_nodes[:limit]

    def stats(self) -> dict:
        return {
            'balance': round(self.balance, 6),
            'level': self.level,
            'level_name': self.level_name,
            'relayed': self.messages_relayed,
            'distributed': self.total_distributed,
        }
