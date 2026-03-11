"""Boss 45: BRIDADS."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

class AdFormat(Enum):
    SPONSORED = "sponsored"
    BANNER = "banner"
    NATIVE = "native"

@dataclass
class AdCampaign:
    campaign_id: int
    advertiser_id: int
    title: str
    content: str
    format: AdFormat = AdFormat.SPONSORED
    budget: float = 0.0
    spent: float = 0.0
    cpm: float = 5.0  # cost per mille
    impressions: int = 0
    clicks: int = 0
    is_active: bool = True
    targeting: Dict[str, str] = field(default_factory=dict)

    @property
    def ctr(self) -> float:
        if self.impressions == 0: return 0.0
        return self.clicks / self.impressions * 100

    @property
    def remaining_budget(self) -> float:
        return max(0, self.budget - self.spent)

    def record_impression(self):
        self.impressions += 1
        self.spent += self.cpm / 1000

    def record_click(self):
        self.clicks += 1

class AdSystem:
    REVENUE_SHARE = 0.50

    def __init__(self):
        self._campaigns: Dict[int, AdCampaign] = {}
        self._next_id = 1

    def create_campaign(self, advertiser_id: int, title: str, content: str,
                        budget: float, cpm: float = 5.0, **targeting) -> AdCampaign:
        c = AdCampaign(campaign_id=self._next_id, advertiser_id=advertiser_id,
                       title=title, content=content, budget=budget, cpm=cpm,
                       targeting=targeting)
        self._campaigns[self._next_id] = c
        self._next_id += 1
        return c

    def serve_ad(self) -> Optional[AdCampaign]:
        for c in self._campaigns.values():
            if c.is_active and c.remaining_budget > 0:
                c.record_impression()
                return c
        return None

    def creator_revenue(self, campaign: AdCampaign) -> float:
        return campaign.spent * self.REVENUE_SHARE

    @property
    def active_campaigns(self) -> int:
        return sum(1 for c in self._campaigns.values() if c.is_active)

    @property
    def total_revenue(self) -> float:
        return sum(c.spent for c in self._campaigns.values())
