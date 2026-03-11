"""Boss 53: MODERATION & SAFETY."""
import time, re
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional

@dataclass
class Report:
    report_id: int
    reporter_id: int
    target_id: int
    reason: str
    content: str = ""
    resolved: bool = False
    timestamp: float = field(default_factory=time.time)

@dataclass
class WordFilter:
    words: Set[str] = field(default_factory=set)
    def add(self, word: str):
        self.words.add(word.lower())
    def check(self, text: str) -> List[str]:
        found = []
        lower = text.lower()
        for w in self.words:
            if w in lower:
                found.append(w)
        return found
    def clean(self, text: str) -> str:
        result = text
        for w in self.words:
            result = re.sub(re.escape(w), "*" * len(w), result, flags=re.IGNORECASE)
        return result

@dataclass
class GroupAdminTools:
    group_id: int
    slow_mode_seconds: int = 0
    anti_flood: bool = False
    max_messages_per_min: int = 20
    banned_users: Set[int] = field(default_factory=set)
    muted_users: Set[int] = field(default_factory=set)

    def ban(self, user_id: int):
        self.banned_users.add(user_id)
    def unban(self, user_id: int):
        self.banned_users.discard(user_id)
    def mute(self, user_id: int):
        self.muted_users.add(user_id)
    def unmute(self, user_id: int):
        self.muted_users.discard(user_id)
    def is_banned(self, user_id: int) -> bool:
        return user_id in self.banned_users
    def is_muted(self, user_id: int) -> bool:
        return user_id in self.muted_users

class ModerationSystem:
    def __init__(self):
        self._reports: List[Report] = []
        self._word_filter = WordFilter()
        self._group_tools: Dict[int, GroupAdminTools] = {}
        self._blocked: Dict[int, Set[int]] = {}

    @property
    def word_filter(self) -> WordFilter:
        return self._word_filter

    def report(self, reporter_id: int, target_id: int, reason: str, content: str = "") -> Report:
        r = Report(report_id=len(self._reports)+1, reporter_id=reporter_id,
                   target_id=target_id, reason=reason, content=content)
        self._reports.append(r)
        return r

    def resolve_report(self, report_id: int):
        for r in self._reports:
            if r.report_id == report_id:
                r.resolved = True

    def get_group_tools(self, group_id: int) -> GroupAdminTools:
        if group_id not in self._group_tools:
            self._group_tools[group_id] = GroupAdminTools(group_id=group_id)
        return self._group_tools[group_id]

    def block_user(self, blocker: int, blocked: int):
        self._blocked.setdefault(blocker, set()).add(blocked)

    def is_blocked(self, blocker: int, target: int) -> bool:
        return target in self._blocked.get(blocker, set())

    @property
    def pending_reports(self) -> int:
        return sum(1 for r in self._reports if not r.resolved)

    @property
    def total_reports(self) -> int:
        return len(self._reports)
