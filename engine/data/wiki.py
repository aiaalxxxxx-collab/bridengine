"""
BridEngine Feature #27 — Offline Wikipedia
Compressed knowledge base (Kiwix-style) accessible through mesh.
"""
import os, hashlib, time, zlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class WikiArticle:
    title: str
    content: str
    categories: List[str] = field(default_factory=list)
    language: str = "en"
    compressed_size: int = 0
    last_updated: float = field(default_factory=time.time)

    @property
    def word_count(self) -> int:
        return len(self.content.split())

    @property
    def summary(self) -> str:
        words = self.content.split()[:50]
        return ' '.join(words) + ('...' if len(self.content.split()) > 50 else '')

class OfflineWiki:
    def __init__(self, language: str = "en"):
        self._language = language
        self._articles: Dict[str, WikiArticle] = {}
        self._index: Dict[str, List[str]] = {}  # word -> article titles
        self._categories: Dict[str, List[str]] = {}
        self._compressed_store: Dict[str, bytes] = {}
        self._total_uncompressed = 0
        self._total_compressed = 0

    @property
    def article_count(self) -> int:
        return len(self._articles)

    @property
    def total_size(self) -> int:
        return self._total_compressed

    @property
    def compression_ratio(self) -> float:
        if self._total_uncompressed == 0:
            return 0.0
        return self._total_compressed / self._total_uncompressed

    def add_article(self, title: str, content: str,
                    categories: List[str] = None) -> WikiArticle:
        compressed = zlib.compress(content.encode(), 9)
        article = WikiArticle(
            title=title, content=content,
            categories=categories or [], language=self._language,
            compressed_size=len(compressed),
        )
        self._articles[title.lower()] = article
        self._compressed_store[title.lower()] = compressed
        self._total_uncompressed += len(content.encode())
        self._total_compressed += len(compressed)
        for word in set(title.lower().split()):
            if word not in self._index:
                self._index[word] = []
            self._index[word].append(title.lower())
        for cat in (categories or []):
            if cat not in self._categories:
                self._categories[cat] = []
            self._categories[cat].append(title.lower())
        return article

    def get(self, title: str) -> Optional[WikiArticle]:
        return self._articles.get(title.lower())

    def search(self, query: str, limit: int = 10) -> List[WikiArticle]:
        words = query.lower().split()
        scores: Dict[str, int] = {}
        for word in words:
            for title in self._index.get(word, []):
                scores[title] = scores.get(title, 0) + 1
            for title, article in self._articles.items():
                if word in article.content.lower():
                    scores[title] = scores.get(title, 0) + 1
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [self._articles[t] for t, _ in ranked[:limit] if t in self._articles]

    def get_by_category(self, category: str) -> List[WikiArticle]:
        titles = self._categories.get(category, [])
        return [self._articles[t] for t in titles if t in self._articles]

    def random_article(self) -> Optional[WikiArticle]:
        if not self._articles:
            return None
        import random
        return random.choice(list(self._articles.values()))

    def decompress(self, title: str) -> Optional[str]:
        data = self._compressed_store.get(title.lower())
        if not data:
            return None
        return zlib.decompress(data).decode()

    def categories(self) -> List[str]:
        return list(self._categories.keys())

    def delete(self, title: str) -> bool:
        key = title.lower()
        if key in self._articles:
            del self._articles[key]
            self._compressed_store.pop(key, None)
            return True
        return False

    def stats(self) -> dict:
        return {
            'articles': self.article_count,
            'compressed_mb': round(self._total_compressed / 1024 / 1024, 4),
            'uncompressed_mb': round(self._total_uncompressed / 1024 / 1024, 4),
            'ratio': round(self.compression_ratio, 3),
            'categories': len(self._categories),
        }
