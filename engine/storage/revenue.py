"""
BridEngine Feature #65 — Revenue Share
Channel creators earn % from ads. YouTube-like creator economy.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class AdCampaign:
    campaign_id: str
    advertiser: str
    budget: float
    spent: float = 0.0
    impressions: int = 0
    clicks: int = 0
    active: bool = True
    created: float = field(default_factory=time.time)

@dataclass
class RevenueEntry:
    entry_id: str
    channel_id: str
    creator: str
    amount: float
    source: str = "ad"
    timestamp: float = field(default_factory=time.time)

class RevenueShare:
    def __init__(self, creator_share: float = 0.70):
        self._creator_share = creator_share
        self._channels: Dict[str, str] = {}
        self._campaigns: Dict[str, AdCampaign] = {}
        self._earnings: Dict[str, float] = {}
        self._entries: List[RevenueEntry] = []
        self._total_revenue = 0.0
        self._payouts: Dict[str, float] = {}

    @property
    def creator_share(self) -> float:
        return self._creator_share

    def register_channel(self, channel_id: str, creator: str):
        self._channels[channel_id] = creator

    def create_campaign(self, advertiser: str, budget: float) -> AdCampaign:
        cid = hashlib.sha256(f"ad:{advertiser}:{time.time()}".encode()).hexdigest()[:12]
        camp = AdCampaign(campaign_id=cid, advertiser=advertiser, budget=budget)
        self._campaigns[cid] = camp
        return camp

    def record_impression(self, campaign_id: str, channel_id: str, cpm: float = 2.0) -> bool:
        camp = self._campaigns.get(campaign_id)
        creator = self._channels.get(channel_id)
        if not camp or not creator or not camp.active:
            return False
        cost = cpm / 1000
        if camp.spent + cost > camp.budget:
            camp.active = False
            return False
        camp.spent += cost
        camp.impressions += 1
        share = cost * self._creator_share
        self._earnings[creator] = self._earnings.get(creator, 0.0) + share
        self._total_revenue += cost
        eid = hashlib.sha256(f"rev:{time.time()}".encode()).hexdigest()[:10]
        self._entries.append(RevenueEntry(eid, channel_id, creator, share))
        return True

    def record_click(self, campaign_id: str, channel_id: str, cpc: float = 0.05) -> bool:
        camp = self._campaigns.get(campaign_id)
        creator = self._channels.get(channel_id)
        if not camp or not creator or not camp.active:
            return False
        if camp.spent + cpc > camp.budget:
            camp.active = False
            return False
        camp.spent += cpc
        camp.clicks += 1
        share = cpc * self._creator_share
        self._earnings[creator] = self._earnings.get(creator, 0.0) + share
        self._total_revenue += cpc
        return True

    def get_earnings(self, creator: str) -> float:
        return self._earnings.get(creator, 0.0)

    def payout(self, creator: str) -> float:
        earnings = self._earnings.get(creator, 0.0)
        if earnings <= 0:
            return 0.0
        self._payouts[creator] = self._payouts.get(creator, 0.0) + earnings
        self._earnings[creator] = 0.0
        return earnings

    def get_total_payouts(self, creator: str) -> float:
        return self._payouts.get(creator, 0.0)

    def leaderboard(self, limit: int = 10) -> List[tuple]:
        combined = {}
        for c, e in self._earnings.items():
            combined[c] = combined.get(c, 0.0) + e
        for c, p in self._payouts.items():
            combined[c] = combined.get(c, 0.0) + p
        return sorted(combined.items(), key=lambda x: x[1], reverse=True)[:limit]

    def get_history(self, creator: str = None, limit: int = 50) -> List[RevenueEntry]:
        entries = self._entries
        if creator:
            entries = [e for e in entries if e.creator == creator]
        return entries[-limit:]

    def stats(self) -> dict:
        return {
            'channels': len(self._channels),
            'campaigns': len(self._campaigns),
            'total_revenue': self._total_revenue,
            'creators_earning': len(self._earnings),
        }
