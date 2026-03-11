"""
BridEngine Feature #43 — AI Smart Reply
Suggests quick replies based on conversation context. Learns your style.
"""
import time, hashlib, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

@dataclass
class SuggestedReply:
    text: str
    confidence: float
    category: str = "general"
    emoji: str = ""

class SmartReply:
    REPLY_TEMPLATES = {
        "greeting": ["Hey!", "Hello!", "Hi there! 👋", "What's up?"],
        "agreement": ["Sure!", "Sounds good 👍", "I agree", "Absolutely!"],
        "disagreement": ["I don't think so", "Not sure about that", "I disagree", "Hmm, maybe not"],
        "thanks": ["Thank you!", "Thanks! 🙏", "Appreciate it!", "Thanks a lot!"],
        "question": ["Good question!", "Let me think...", "I'm not sure", "What do you mean?"],
        "farewell": ["See you!", "Bye! 👋", "Talk later!", "Take care!"],
        "affirmative": ["Yes!", "Yeah 👍", "Of course!", "Definitely!"],
        "negative": ["No", "Nope", "Not really", "I can't"],
        "emotional": ["That's great! 🎉", "Oh no 😔", "Wow!", "Nice! 🔥"],
    }
    PATTERNS = {
        r'\b(hi|hello|hey|sup)\b': "greeting",
        r'\b(thanks|thank you|thx)\b': "thanks",
        r'\b(bye|goodbye|see you|later)\b': "farewell",
        r'\?$': "question",
        r'\b(agree|right|correct)\b': "agreement",
        r'\b(yes|yeah|yep)\b': "affirmative",
        r'\b(no|nope|nah)\b': "negative",
        r'\b(great|awesome|amazing|cool|nice)\b': "emotional",
    }

    def __init__(self):
        self._user_style: Dict[str, int] = {}
        self._custom_replies: Dict[str, List[str]] = {}
        self._history: List[Tuple[str, str]] = []  # (input, chosen_reply)
        self._suggestions_made = 0
        self._suggestions_used = 0
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def suggestions_made(self) -> int:
        return self._suggestions_made

    @property
    def suggestions_used(self) -> int:
        return self._suggestions_used

    @property
    def accuracy(self) -> float:
        if self._suggestions_made == 0:
            return 0.0
        return round(self._suggestions_used / self._suggestions_made, 3)

    def enable(self):
        self._enabled = True

    def disable(self):
        self._enabled = False

    def suggest(self, message: str, limit: int = 3) -> List[SuggestedReply]:
        if not self._enabled:
            return []
        category = self._classify(message)
        templates = self._custom_replies.get(category,
                    self.REPLY_TEMPLATES.get(category, self.REPLY_TEMPLATES["agreement"]))
        suggestions = []
        for i, text in enumerate(templates[:limit]):
            conf = max(0.5, 0.95 - i * 0.1)
            suggestions.append(SuggestedReply(text=text, confidence=conf, category=category))
        self._suggestions_made += 1
        return suggestions

    def use_suggestion(self, message: str, reply: str):
        self._history.append((message, reply))
        self._suggestions_used += 1
        cat = self._classify(message)
        self._user_style[cat] = self._user_style.get(cat, 0) + 1

    def add_custom_replies(self, category: str, replies: List[str]):
        self._custom_replies[category] = replies

    def _classify(self, text: str) -> str:
        text_lower = text.lower().strip()
        for pattern, category in self.PATTERNS.items():
            if re.search(pattern, text_lower):
                return category
        return "agreement"

    def get_style_stats(self) -> Dict[str, int]:
        return dict(self._user_style)

    def get_history(self, limit: int = 20) -> List[Tuple[str, str]]:
        return self._history[-limit:]

    def reset_learning(self):
        self._user_style.clear()
        self._history.clear()
        self._suggestions_used = 0

    def stats(self) -> dict:
        return {
            'made': self._suggestions_made,
            'used': self._suggestions_used,
            'accuracy': self.accuracy,
            'style_cats': len(self._user_style),
        }
