"""Boss 44: CREATOR TOOLS."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class PaidSubscription:
    channel_id: int
    price_stars: int
    title: str = ""
    subscriber_count: int = 0
    is_active: bool = True

@dataclass
class PaidPost:
    post_id: int
    channel_id: int
    preview_text: str
    full_text: str
    price_stars: int
    purchases: int = 0

    @property
    def revenue(self) -> int:
        return self.purchases * self.price_stars

@dataclass
class DonationButton:
    channel_id: int
    amounts: List[int] = field(default_factory=lambda: [10, 50, 100])
    total_received: int = 0
    donor_count: int = 0

@dataclass
class CreatorDashboard:
    creator_id: int
    total_earnings: int = 0
    subscriber_count: int = 0
    post_count: int = 0
    avg_views: float = 0.0

    @property
    def engagement_rate(self) -> float:
        if self.subscriber_count == 0:
            return 0.0
        return min(self.avg_views / self.subscriber_count * 100, 100.0)

class CreatorPlatform:
    def __init__(self):
        self._subscriptions: Dict[int, PaidSubscription] = {}
        self._posts: List[PaidPost] = []
        self._donations: Dict[int, DonationButton] = {}
        self._dashboards: Dict[int, CreatorDashboard] = {}

    def create_subscription(self, channel_id: int, price: int, title: str = "") -> PaidSubscription:
        sub = PaidSubscription(channel_id=channel_id, price_stars=price, title=title)
        self._subscriptions[channel_id] = sub
        return sub

    def create_paid_post(self, channel_id: int, preview: str, full: str, price: int) -> PaidPost:
        post = PaidPost(post_id=len(self._posts)+1, channel_id=channel_id,
                        preview_text=preview, full_text=full, price_stars=price)
        self._posts.append(post)
        return post

    def setup_donations(self, channel_id: int, amounts: List[int] = None) -> DonationButton:
        btn = DonationButton(channel_id=channel_id, amounts=amounts or [10, 50, 100])
        self._donations[channel_id] = btn
        return btn

    def get_dashboard(self, creator_id: int) -> CreatorDashboard:
        if creator_id not in self._dashboards:
            self._dashboards[creator_id] = CreatorDashboard(creator_id=creator_id)
        return self._dashboards[creator_id]

    @property
    def subscription_count(self) -> int:
        return len(self._subscriptions)

    @property
    def post_count(self) -> int:
        return len(self._posts)
