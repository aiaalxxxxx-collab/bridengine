"""Boss 58: ANALYTICS DASHBOARD."""
import time
from dataclasses import dataclass, field
from typing import Dict, List

@dataclass
class DailyMetric:
    date: str
    dau: int = 0
    mau: int = 0
    messages_sent: int = 0
    new_users: int = 0

@dataclass
class RevenueMetric:
    source: str  # "premium", "stars", "ads"
    amount: float = 0.0
    currency: str = "USD"

@dataclass
class ChannelAnalytics:
    channel_id: int
    subscribers: int = 0
    views: int = 0
    shares: int = 0
    @property
    def engagement_rate(self) -> float:
        if self.subscribers == 0: return 0.0
        return min(self.views / self.subscribers * 100, 100.0)

class AnalyticsDashboard:
    def __init__(self):
        self._daily: List[DailyMetric] = []
        self._revenue: List[RevenueMetric] = []
        self._channels: Dict[int, ChannelAnalytics] = {}

    def record_daily(self, date: str, dau: int = 0, mau: int = 0,
                     messages: int = 0, new_users: int = 0):
        self._daily.append(DailyMetric(date=date, dau=dau, mau=mau,
                                        messages_sent=messages, new_users=new_users))

    def record_revenue(self, source: str, amount: float):
        self._revenue.append(RevenueMetric(source=source, amount=amount))

    def get_channel(self, channel_id: int) -> ChannelAnalytics:
        if channel_id not in self._channels:
            self._channels[channel_id] = ChannelAnalytics(channel_id=channel_id)
        return self._channels[channel_id]

    @property
    def total_revenue(self) -> float:
        return sum(r.amount for r in self._revenue)

    @property
    def latest_dau(self) -> int:
        return self._daily[-1].dau if self._daily else 0

    @property
    def revenue_by_source(self) -> Dict[str, float]:
        result: Dict[str, float] = {}
        for r in self._revenue:
            result[r.source] = result.get(r.source, 0) + r.amount
        return result

    @property
    def day_count(self) -> int:
        return len(self._daily)
