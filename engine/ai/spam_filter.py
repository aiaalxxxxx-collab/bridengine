"""
BridEngine Feature #44 — AI Spam Filter
ML-based spam detection. Learns from user reports. Local inference.
"""
import time, hashlib, re, math
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set

@dataclass
class SpamResult:
    is_spam: bool
    confidence: float
    reason: str = ""
    category: str = "clean"  # clean, spam, phishing, scam, flood

@dataclass
class SpamReport:
    msg_id: str
    reported_by: str
    reason: str
    timestamp: float = field(default_factory=time.time)

class SpamFilter:
    SPAM_KEYWORDS = {
        "free money", "click here", "winner", "lottery", "prize",
        "act now", "limited time", "buy now", "cheap", "discount",
        "earn money", "work from home", "crypto airdrop", "send btc",
    }
    PHISHING_PATTERNS = [
        r'https?://\S*login\S*', r'verify your account',
        r'password.*expir', r'click.*link.*urgent',
    ]

    def __init__(self):
        self._word_scores: Dict[str, float] = {}
        self._reports: List[SpamReport] = []
        self._whitelist: Set[str] = set()
        self._blacklist: Set[str] = set()
        self._total_scanned = 0
        self._total_blocked = 0
        self._flood_tracker: Dict[str, List[float]] = {}
        self._flood_threshold = 10  # msgs per 10 sec
        self._sensitivity = 0.5
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def total_scanned(self) -> int:
        return self._total_scanned

    @property
    def total_blocked(self) -> int:
        return self._total_blocked

    @property
    def report_count(self) -> int:
        return len(self._reports)

    def enable(self):
        self._enabled = True

    def disable(self):
        self._enabled = False

    def set_sensitivity(self, level: float):
        self._sensitivity = max(0.0, min(1.0, level))

    def check(self, text: str, sender: str = "") -> SpamResult:
        if not self._enabled:
            return SpamResult(False, 0.0, category="clean")
        self._total_scanned += 1
        if sender in self._whitelist:
            return SpamResult(False, 0.0, "whitelisted", "clean")
        if sender and sender in self._blacklist:
            self._total_blocked += 1
            return SpamResult(True, 1.0, "blacklisted", "spam")
        score = 0.0
        reasons = []
        text_lower = text.lower()
        for kw in self.SPAM_KEYWORDS:
            if kw in text_lower:
                score += 0.3
                reasons.append(f"keyword:{kw}")
        for pat in self.PHISHING_PATTERNS:
            if re.search(pat, text_lower):
                score += 0.4
                reasons.append("phishing_pattern")
        if len(text) > 0:
            caps_ratio = sum(1 for c in text if c.isupper()) / len(text)
            if caps_ratio > 0.7 and len(text) > 10:
                score += 0.2
                reasons.append("excessive_caps")
        if sender and self._is_flooding(sender):
            score += 0.5
            reasons.append("flooding")
        for word, ws in self._word_scores.items():
            if word in text_lower:
                score += ws
        score = min(score, 1.0)
        is_spam = score >= self._sensitivity
        category = "clean"
        if is_spam:
            self._total_blocked += 1
            if "phishing_pattern" in reasons: category = "phishing"
            elif "flooding" in reasons: category = "flood"
            else: category = "spam"
        return SpamResult(is_spam, round(score, 3), "; ".join(reasons), category)

    def _is_flooding(self, sender: str) -> bool:
        now = time.time()
        if sender not in self._flood_tracker:
            self._flood_tracker[sender] = []
        self._flood_tracker[sender].append(now)
        self._flood_tracker[sender] = [t for t in self._flood_tracker[sender] if now - t < 10]
        return len(self._flood_tracker[sender]) > self._flood_threshold

    def report_spam(self, msg_id: str, reported_by: str, text: str, reason: str = ""):
        self._reports.append(SpamReport(msg_id, reported_by, reason))
        for word in text.lower().split():
            self._word_scores[word] = self._word_scores.get(word, 0) + 0.05

    def whitelist_user(self, user_id: str):
        self._whitelist.add(user_id)
        self._blacklist.discard(user_id)

    def blacklist_user(self, user_id: str):
        self._blacklist.add(user_id)
        self._whitelist.discard(user_id)

    def is_whitelisted(self, user_id: str) -> bool:
        return user_id in self._whitelist

    def is_blacklisted(self, user_id: str) -> bool:
        return user_id in self._blacklist

    def get_reports(self, limit: int = 50) -> List[SpamReport]:
        return self._reports[-limit:]

    def train_word(self, word: str, score: float):
        self._word_scores[word.lower()] = score

    def stats(self) -> dict:
        return {
            'scanned': self._total_scanned,
            'blocked': self._total_blocked,
            'reports': self.report_count,
            'sensitivity': self._sensitivity,
            'block_rate': round(self._total_blocked / max(self._total_scanned, 1), 3),
        }
