"""
BridEngine Feature #71 — Mini Apps Platform
App store inside messenger. Load/run sandboxed mini-apps. Like Telegram but uncensored.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

class AppState(Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    SUSPENDED = "suspended"
    REMOVED = "removed"

class AppCategory(Enum):
    GAME = "game"
    FINANCE = "finance"
    SOCIAL = "social"
    UTILITY = "utility"
    EDUCATION = "education"
    ENTERTAINMENT = "entertainment"

@dataclass
class MiniApp:
    app_id: str
    name: str
    developer: str
    category: AppCategory
    description: str = ""
    version: str = "1.0.0"
    state: AppState = AppState.DRAFT
    installs: int = 0
    rating: float = 0.0
    ratings_count: int = 0
    created: float = field(default_factory=time.time)
    permissions: List[str] = field(default_factory=list)
    size_kb: int = 0

class MiniAppPlatform:
    def __init__(self):
        self._apps: Dict[str, MiniApp] = {}
        self._installed: Dict[str, set] = {}
        self._reviews: Dict[str, List[Dict]] = {}
        self._counter = 0

    @property
    def app_count(self) -> int:
        return len(self._apps)

    @property
    def published_count(self) -> int:
        return sum(1 for a in self._apps.values() if a.state == AppState.PUBLISHED)

    def submit(self, name: str, developer: str, category: AppCategory,
               description: str = "", permissions: List[str] = None) -> MiniApp:
        self._counter += 1
        aid = hashlib.sha256(f"app:{name}:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        app = MiniApp(app_id=aid, name=name, developer=developer, category=category,
                      description=description, permissions=permissions or [])
        self._apps[aid] = app
        return app

    def publish(self, app_id: str) -> bool:
        app = self._apps.get(app_id)
        if app and app.state == AppState.DRAFT:
            app.state = AppState.PUBLISHED
            return True
        return False

    def suspend(self, app_id: str) -> bool:
        app = self._apps.get(app_id)
        if app and app.state == AppState.PUBLISHED:
            app.state = AppState.SUSPENDED
            return True
        return False

    def install(self, app_id: str, user_id: str) -> bool:
        app = self._apps.get(app_id)
        if not app or app.state != AppState.PUBLISHED:
            return False
        if user_id not in self._installed:
            self._installed[user_id] = set()
        if app_id in self._installed[user_id]:
            return False
        self._installed[user_id].add(app_id)
        app.installs += 1
        return True

    def uninstall(self, app_id: str, user_id: str) -> bool:
        if user_id in self._installed and app_id in self._installed[user_id]:
            self._installed[user_id].remove(app_id)
            return True
        return False

    def rate(self, app_id: str, user_id: str, score: float, review: str = "") -> bool:
        app = self._apps.get(app_id)
        if not app or score < 1 or score > 5:
            return False
        total = app.rating * app.ratings_count + score
        app.ratings_count += 1
        app.rating = total / app.ratings_count
        if app_id not in self._reviews:
            self._reviews[app_id] = []
        self._reviews[app_id].append({"user": user_id, "score": score, "review": review})
        return True

    def search(self, query: str = "", category: AppCategory = None) -> List[MiniApp]:
        results = [a for a in self._apps.values() if a.state == AppState.PUBLISHED]
        if query:
            q = query.lower()
            results = [a for a in results if q in a.name.lower() or q in a.description.lower()]
        if category:
            results = [a for a in results if a.category == category]
        return results

    def get_app(self, app_id: str) -> Optional[MiniApp]:
        return self._apps.get(app_id)

    def get_user_apps(self, user_id: str) -> List[MiniApp]:
        ids = self._installed.get(user_id, set())
        return [self._apps[aid] for aid in ids if aid in self._apps]

    def get_reviews(self, app_id: str) -> List[Dict]:
        return self._reviews.get(app_id, [])

    def top_apps(self, limit: int = 10) -> List[MiniApp]:
        published = [a for a in self._apps.values() if a.state == AppState.PUBLISHED]
        return sorted(published, key=lambda a: a.installs, reverse=True)[:limit]

    def stats(self) -> dict:
        return {
            'apps': self.app_count, 'published': self.published_count,
            'installs': sum(a.installs for a in self._apps.values()),
        }
