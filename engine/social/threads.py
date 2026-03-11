"""
BridEngine Feature #78 — Threads (Forum Mode)
Reddit/Discord-style threads inside groups.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class ThreadPost:
    post_id: str
    author: str
    content: str
    created: float = field(default_factory=time.time)
    edited: bool = False
    upvotes: int = 0
    downvotes: int = 0
    voters: Dict[str, int] = field(default_factory=dict)

@dataclass
class Thread:
    thread_id: str
    title: str
    creator: str
    group_id: str
    posts: List[ThreadPost] = field(default_factory=list)
    pinned: bool = False
    locked: bool = False
    created: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)

class ThreadsManager:
    def __init__(self):
        self._threads: Dict[str, Thread] = {}
        self._counter = 0

    @property
    def thread_count(self) -> int:
        return len(self._threads)

    def create(self, title: str, creator: str, group_id: str,
               content: str = "", tags: List[str] = None) -> Thread:
        self._counter += 1
        tid = hashlib.sha256(f"thread:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        thread = Thread(thread_id=tid, title=title, creator=creator, group_id=group_id, tags=tags or [])
        if content:
            self._counter += 1
            pid = hashlib.sha256(f"post:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
            thread.posts.append(ThreadPost(post_id=pid, author=creator, content=content))
        self._threads[tid] = thread
        return thread

    def reply(self, thread_id: str, author: str, content: str) -> Optional[ThreadPost]:
        t = self._threads.get(thread_id)
        if not t or t.locked:
            return None
        self._counter += 1
        pid = hashlib.sha256(f"post:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        post = ThreadPost(post_id=pid, author=author, content=content)
        t.posts.append(post)
        return post

    def vote(self, thread_id: str, post_id: str, user: str, up: bool) -> bool:
        t = self._threads.get(thread_id)
        if not t: return False
        for p in t.posts:
            if p.post_id == post_id:
                if user in p.voters:
                    return False
                p.voters[user] = 1 if up else -1
                if up: p.upvotes += 1
                else: p.downvotes += 1
                return True
        return False

    def pin(self, thread_id: str) -> bool:
        t = self._threads.get(thread_id)
        if t: t.pinned = True; return True
        return False

    def lock(self, thread_id: str) -> bool:
        t = self._threads.get(thread_id)
        if t: t.locked = True; return True
        return False

    def get_thread(self, thread_id: str) -> Optional[Thread]:
        return self._threads.get(thread_id)

    def get_group_threads(self, group_id: str) -> List[Thread]:
        return sorted(
            [t for t in self._threads.values() if t.group_id == group_id],
            key=lambda t: (t.pinned, t.created), reverse=True
        )

    def search(self, query: str) -> List[Thread]:
        q = query.lower()
        return [t for t in self._threads.values()
                if q in t.title.lower() or any(q in p.content.lower() for p in t.posts)]

    def post_count(self, thread_id: str) -> int:
        t = self._threads.get(thread_id)
        return len(t.posts) if t else 0

    def stats(self) -> dict:
        total_posts = sum(len(t.posts) for t in self._threads.values())
        return {'threads': self.thread_count, 'posts': total_posts}
