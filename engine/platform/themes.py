"""
BridEngine Feature #87 — Custom Themes SDK (was #88 in MD)
Create and sell custom themes.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class Theme:
    theme_id: str
    name: str
    creator: str
    colors: Dict[str, str] = field(default_factory=dict)
    font: str = "default"
    price: float = 0.0
    installs: int = 0
    rating: float = 0.0
    ratings_count: int = 0
    published: bool = False
    created: float = field(default_factory=time.time)

class ThemeSDK:
    def __init__(self):
        self._themes: Dict[str, Theme] = {}
        self._user_theme: Dict[str, str] = {}
        self._counter = 0

    @property
    def theme_count(self) -> int:
        return len(self._themes)

    def create(self, name: str, creator: str, colors: Dict[str, str] = None,
               font: str = "default", price: float = 0.0) -> Theme:
        self._counter += 1
        tid = hashlib.sha256(f"theme:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        theme = Theme(theme_id=tid, name=name, creator=creator,
                      colors=colors or {"bg": "#000", "text": "#fff", "accent": "#00f"},
                      font=font, price=price)
        self._themes[tid] = theme
        return theme

    def publish(self, theme_id: str) -> bool:
        t = self._themes.get(theme_id)
        if t:
            t.published = True
            return True
        return False

    def install(self, theme_id: str, user_id: str) -> bool:
        t = self._themes.get(theme_id)
        if not t or not t.published:
            return False
        t.installs += 1
        self._user_theme[user_id] = theme_id
        return True

    def rate(self, theme_id: str, score: float) -> bool:
        t = self._themes.get(theme_id)
        if not t or score < 1 or score > 5:
            return False
        total = t.rating * t.ratings_count + score
        t.ratings_count += 1
        t.rating = total / t.ratings_count
        return True

    def get_theme(self, theme_id: str) -> Optional[Theme]:
        return self._themes.get(theme_id)

    def get_user_theme(self, user_id: str) -> Optional[Theme]:
        tid = self._user_theme.get(user_id)
        return self._themes.get(tid) if tid else None

    def search(self, query: str = "") -> List[Theme]:
        results = [t for t in self._themes.values() if t.published]
        if query:
            q = query.lower()
            results = [t for t in results if q in t.name.lower()]
        return results

    def top_themes(self, limit: int = 10) -> List[Theme]:
        published = [t for t in self._themes.values() if t.published]
        return sorted(published, key=lambda t: t.installs, reverse=True)[:limit]

    def stats(self) -> dict:
        return {
            'themes': self.theme_count,
            'published': sum(1 for t in self._themes.values() if t.published),
            'installs': sum(t.installs for t in self._themes.values()),
        }
