"""
BridEngine Feature #80 — Achievements & XP
Gamification: XP, levels, badges, streaks, leaderboard.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class BadgeRarity(Enum):
    COMMON = "common"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"

@dataclass
class Badge:
    badge_id: str
    name: str
    description: str
    rarity: BadgeRarity
    icon: str = ""
    requirement: str = ""

@dataclass
class UserProfile:
    user_id: str
    xp: int = 0
    level: int = 1
    badges: List[str] = field(default_factory=list)
    streak_days: int = 0
    last_active: float = field(default_factory=time.time)
    actions: Dict[str, int] = field(default_factory=dict)

class AchievementSystem:
    XP_PER_LEVEL = 100

    def __init__(self):
        self._profiles: Dict[str, UserProfile] = {}
        self._badges: Dict[str, Badge] = {}
        self._xp_rules: Dict[str, int] = {
            "message_sent": 1, "call_made": 5, "file_shared": 3,
            "tip_sent": 10, "bounty_completed": 50, "daily_login": 5,
        }

    @property
    def user_count(self) -> int:
        return len(self._profiles)

    @property
    def badge_count(self) -> int:
        return len(self._badges)

    def get_or_create(self, user_id: str) -> UserProfile:
        if user_id not in self._profiles:
            self._profiles[user_id] = UserProfile(user_id=user_id)
        return self._profiles[user_id]

    def add_badge(self, name: str, description: str, rarity: BadgeRarity,
                  requirement: str = "") -> Badge:
        bid = hashlib.sha256(f"badge:{name}".encode()).hexdigest()[:10]
        badge = Badge(badge_id=bid, name=name, description=description,
                      rarity=rarity, requirement=requirement)
        self._badges[bid] = badge
        return badge

    def award_badge(self, user_id: str, badge_id: str) -> bool:
        profile = self.get_or_create(user_id)
        if badge_id not in self._badges or badge_id in profile.badges:
            return False
        profile.badges.append(badge_id)
        return True

    def add_xp(self, user_id: str, action: str) -> int:
        xp = self._xp_rules.get(action, 0)
        if xp <= 0:
            return 0
        profile = self.get_or_create(user_id)
        profile.xp += xp
        profile.actions[action] = profile.actions.get(action, 0) + 1
        profile.level = (profile.xp // self.XP_PER_LEVEL) + 1
        profile.last_active = time.time()
        return xp

    def get_level(self, user_id: str) -> int:
        return self.get_or_create(user_id).level

    def get_xp(self, user_id: str) -> int:
        return self.get_or_create(user_id).xp

    def get_badges(self, user_id: str) -> List[Badge]:
        profile = self.get_or_create(user_id)
        return [self._badges[bid] for bid in profile.badges if bid in self._badges]

    def update_streak(self, user_id: str) -> int:
        profile = self.get_or_create(user_id)
        now = time.time()
        if now - profile.last_active < 86400 * 2:
            profile.streak_days += 1
        else:
            profile.streak_days = 1
        profile.last_active = now
        return profile.streak_days

    def leaderboard(self, limit: int = 10) -> List[UserProfile]:
        return sorted(self._profiles.values(), key=lambda p: p.xp, reverse=True)[:limit]

    def set_xp_rule(self, action: str, xp: int):
        self._xp_rules[action] = xp

    def stats(self) -> dict:
        return {
            'users': self.user_count,
            'badges': self.badge_count,
            'total_xp': sum(p.xp for p in self._profiles.values()),
        }
