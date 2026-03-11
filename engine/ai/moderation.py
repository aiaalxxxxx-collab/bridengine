"""
BridEngine Feature #50 — AI Content Moderation
Auto-detect harmful content. Configurable per community.
"""
import time, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Set
from enum import Enum

class ContentCategory(Enum):
    SAFE = "safe"
    VIOLENCE = "violence"
    HATE_SPEECH = "hate_speech"
    NSFW = "nsfw"
    HARASSMENT = "harassment"
    SELF_HARM = "self_harm"
    ILLEGAL = "illegal"

class ModerationAction(Enum):
    ALLOW = "allow"
    WARN = "warn"
    HIDE = "hide"
    BLOCK = "block"

@dataclass
class ModerationResult:
    category: ContentCategory
    action: ModerationAction
    confidence: float
    flags: List[str] = field(default_factory=list)
    reason: str = ""

@dataclass
class ModerationPolicy:
    violence: ModerationAction = ModerationAction.WARN
    hate_speech: ModerationAction = ModerationAction.BLOCK
    nsfw: ModerationAction = ModerationAction.HIDE
    harassment: ModerationAction = ModerationAction.BLOCK
    self_harm: ModerationAction = ModerationAction.BLOCK
    illegal: ModerationAction = ModerationAction.BLOCK

class ContentModerator:
    VIOLENCE_WORDS = {"kill", "murder", "attack", "weapon", "bomb", "shoot", "stab", "die"}
    HATE_WORDS = {"racist", "sexist", "bigot", "supremacy"}
    HARASSMENT_WORDS = {"threat", "bully", "harass", "stalk", "dox", "swat"}

    def __init__(self, policy: ModerationPolicy = None):
        self._policy = policy or ModerationPolicy()
        self._total_moderated = 0
        self._total_flagged = 0
        self._history: List[ModerationResult] = []
        self._appeal_queue: List[str] = []
        self._custom_rules: Dict[str, ContentCategory] = {}
        self._enabled = True
        self._exempt_users: Set[str] = set()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def total_moderated(self) -> int:
        return self._total_moderated

    @property
    def total_flagged(self) -> int:
        return self._total_flagged

    @property
    def appeal_count(self) -> int:
        return len(self._appeal_queue)

    def enable(self):
        self._enabled = True

    def disable(self):
        self._enabled = False

    def set_policy(self, policy: ModerationPolicy):
        self._policy = policy

    def exempt_user(self, user_id: str):
        self._exempt_users.add(user_id)

    def add_rule(self, keyword: str, category: ContentCategory):
        self._custom_rules[keyword.lower()] = category

    def moderate(self, text: str, user_id: str = "") -> ModerationResult:
        if not self._enabled or user_id in self._exempt_users:
            return ModerationResult(ContentCategory.SAFE, ModerationAction.ALLOW, 1.0)
        self._total_moderated += 1
        words = set(re.findall(r'\w+', text.lower()))
        flags = []
        category = ContentCategory.SAFE
        action = ModerationAction.ALLOW
        confidence = 0.0
        for kw, cat in self._custom_rules.items():
            if kw in text.lower():
                flags.append(f"custom:{kw}")
                category = cat
                confidence = 0.9
        if not flags:
            if words & self.VIOLENCE_WORDS:
                category = ContentCategory.VIOLENCE
                flags.extend(words & self.VIOLENCE_WORDS)
                confidence = len(words & self.VIOLENCE_WORDS) * 0.25
            if words & self.HATE_WORDS:
                category = ContentCategory.HATE_SPEECH
                flags.extend(words & self.HATE_WORDS)
                confidence = max(confidence, len(words & self.HATE_WORDS) * 0.3)
            if words & self.HARASSMENT_WORDS:
                category = ContentCategory.HARASSMENT
                flags.extend(words & self.HARASSMENT_WORDS)
                confidence = max(confidence, len(words & self.HARASSMENT_WORDS) * 0.3)
        confidence = min(1.0, max(confidence, 0.0))
        if category != ContentCategory.SAFE:
            action_map = {
                ContentCategory.VIOLENCE: self._policy.violence,
                ContentCategory.HATE_SPEECH: self._policy.hate_speech,
                ContentCategory.NSFW: self._policy.nsfw,
                ContentCategory.HARASSMENT: self._policy.harassment,
                ContentCategory.SELF_HARM: self._policy.self_harm,
                ContentCategory.ILLEGAL: self._policy.illegal,
            }
            action = action_map.get(category, ModerationAction.WARN)
            self._total_flagged += 1
        result = ModerationResult(
            category=category, action=action,
            confidence=round(confidence, 3), flags=flags,
            reason=f"Detected: {', '.join(flags)}" if flags else "",
        )
        self._history.append(result)
        return result

    def appeal(self, msg_id: str) -> bool:
        self._appeal_queue.append(msg_id)
        return True

    def review_appeal(self) -> Optional[str]:
        if self._appeal_queue:
            return self._appeal_queue.pop(0)
        return None

    def get_history(self, limit: int = 50) -> List[ModerationResult]:
        return self._history[-limit:]

    def stats(self) -> dict:
        return {
            'moderated': self._total_moderated,
            'flagged': self._total_flagged,
            'appeals': self.appeal_count,
            'flag_rate': round(self._total_flagged / max(self._total_moderated, 1), 3),
        }
