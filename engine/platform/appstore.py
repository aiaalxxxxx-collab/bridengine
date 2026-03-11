"""Boss 47: APP STORE."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum

class ReviewStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class AppCategory(Enum):
    GAMES = "games"
    SOCIAL = "social"
    FINANCE = "finance"
    TOOLS = "tools"
    EDUCATION = "education"

@dataclass
class MiniAppSubmission:
    app_id: str
    title: str
    developer_id: int
    url: str
    category: AppCategory = AppCategory.TOOLS
    description: str = ""
    version: str = "1.0"
    status: ReviewStatus = ReviewStatus.PENDING
    submitted: float = field(default_factory=time.time)
    rating: float = 0.0
    install_count: int = 0
    icon_url: str = ""

    @property
    def is_approved(self) -> bool:
        return self.status == ReviewStatus.APPROVED

@dataclass
class AppReview:
    user_id: int
    app_id: str
    rating: int  # 1-5
    comment: str = ""
    timestamp: float = field(default_factory=time.time)

class AppStore:
    def __init__(self):
        self._apps: Dict[str, MiniAppSubmission] = {}
        self._reviews: Dict[str, List[AppReview]] = {}

    def submit(self, app_id: str, title: str, dev_id: int, url: str,
               category: AppCategory = AppCategory.TOOLS, desc: str = "") -> MiniAppSubmission:
        sub = MiniAppSubmission(app_id=app_id, title=title, developer_id=dev_id,
                                url=url, category=category, description=desc)
        self._apps[app_id] = sub
        return sub

    def approve(self, app_id: str) -> bool:
        if app_id in self._apps:
            self._apps[app_id].status = ReviewStatus.APPROVED
            return True
        return False

    def reject(self, app_id: str) -> bool:
        if app_id in self._apps:
            self._apps[app_id].status = ReviewStatus.REJECTED
            return True
        return False

    def search(self, query: str) -> List[MiniAppSubmission]:
        q = query.lower()
        return [a for a in self._apps.values()
                if a.is_approved and (q in a.title.lower() or q in a.description.lower())]

    def get_by_category(self, cat: AppCategory) -> List[MiniAppSubmission]:
        return [a for a in self._apps.values() if a.is_approved and a.category == cat]

    def add_review(self, user_id: int, app_id: str, rating: int, comment: str = "") -> Optional[AppReview]:
        if app_id not in self._apps:
            return None
        review = AppReview(user_id=user_id, app_id=app_id, rating=max(1, min(5, rating)), comment=comment)
        self._reviews.setdefault(app_id, []).append(review)
        reviews = self._reviews[app_id]
        self._apps[app_id].rating = sum(r.rating for r in reviews) / len(reviews)
        return review

    @property
    def app_count(self) -> int:
        return len(self._apps)

    @property
    def approved_count(self) -> int:
        return sum(1 for a in self._apps.values() if a.is_approved)
