"""
BridEngine Feature #46 — AI Sentiment Analysis
Detect emotional tone of messages. Mood tracking per chat.
"""
import time, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple
from enum import Enum

class Mood(Enum):
    VERY_NEGATIVE = -2
    NEGATIVE = -1
    NEUTRAL = 0
    POSITIVE = 1
    VERY_POSITIVE = 2

@dataclass
class SentimentResult:
    score: float  # -1.0 to 1.0
    mood: Mood
    dominant_emotion: str
    confidence: float
    emotions: Dict[str, float] = field(default_factory=dict)

class SentimentAnalyzer:
    POSITIVE_WORDS = {
        "good", "great", "awesome", "amazing", "love", "happy", "excellent",
        "wonderful", "fantastic", "nice", "cool", "perfect", "beautiful",
        "best", "brilliant", "superb", "fire", "wow", "yay",
    }
    NEGATIVE_WORDS = {
        "bad", "terrible", "awful", "hate", "sad", "angry", "horrible",
        "worst", "ugly", "stupid", "boring", "annoying", "disgusting",
        "fail", "broken", "disappointed", "sucks", "trash",
    }
    EMOTION_KEYWORDS = {
        "joy": {"happy", "joy", "excited", "yay", "amazing", "love", "great"},
        "anger": {"angry", "furious", "rage", "mad", "hate", "annoying"},
        "sadness": {"sad", "depressed", "unhappy", "cry", "lonely", "miss"},
        "fear": {"scared", "afraid", "worried", "anxious", "panic", "terror"},
        "surprise": {"wow", "omg", "unexpected", "shocked", "whoa", "really"},
    }

    def __init__(self):
        self._history: List[SentimentResult] = []
        self._chat_moods: Dict[str, List[float]] = {}
        self._total_analyzed = 0

    @property
    def total_analyzed(self) -> int:
        return self._total_analyzed

    def analyze(self, text: str, chat_id: str = "") -> SentimentResult:
        words = set(re.findall(r'\w+', text.lower()))
        pos = len(words & self.POSITIVE_WORDS)
        neg = len(words & self.NEGATIVE_WORDS)
        emoji_pos = text.count('😊') + text.count('❤') + text.count('🔥') + text.count('👍') + text.count('😄')
        emoji_neg = text.count('😢') + text.count('😡') + text.count('💔') + text.count('👎') + text.count('😤')
        pos += emoji_pos * 0.5
        neg += emoji_neg * 0.5
        total = pos + neg
        if total == 0:
            score = 0.0
        else:
            score = (pos - neg) / total
        score = max(-1.0, min(1.0, score))
        if score > 0.5: mood = Mood.VERY_POSITIVE
        elif score > 0.1: mood = Mood.POSITIVE
        elif score < -0.5: mood = Mood.VERY_NEGATIVE
        elif score < -0.1: mood = Mood.NEGATIVE
        else: mood = Mood.NEUTRAL
        emotions = {}
        for emotion, keywords in self.EMOTION_KEYWORDS.items():
            match_count = len(words & keywords)
            if match_count > 0:
                emotions[emotion] = round(match_count / max(len(words), 1), 3)
        dominant = max(emotions, key=emotions.get) if emotions else "neutral"
        confidence = min(1.0, total * 0.2 + 0.3)
        result = SentimentResult(
            score=round(score, 3), mood=mood,
            dominant_emotion=dominant, confidence=round(confidence, 3),
            emotions=emotions,
        )
        self._history.append(result)
        self._total_analyzed += 1
        if chat_id:
            if chat_id not in self._chat_moods:
                self._chat_moods[chat_id] = []
            self._chat_moods[chat_id].append(score)
        return result

    def get_chat_mood(self, chat_id: str) -> float:
        scores = self._chat_moods.get(chat_id, [])
        if not scores:
            return 0.0
        return round(sum(scores) / len(scores), 3)

    def get_chat_trend(self, chat_id: str, window: int = 10) -> str:
        scores = self._chat_moods.get(chat_id, [])
        if len(scores) < 2:
            return "stable"
        recent = scores[-window:]
        if len(recent) < 2:
            return "stable"
        first_half = sum(recent[:len(recent)//2]) / (len(recent)//2)
        second_half = sum(recent[len(recent)//2:]) / (len(recent) - len(recent)//2)
        diff = second_half - first_half
        if diff > 0.2: return "improving"
        elif diff < -0.2: return "declining"
        return "stable"

    def batch_analyze(self, texts: List[str]) -> List[SentimentResult]:
        return [self.analyze(t) for t in texts]

    def history(self, limit: int = 50) -> List[SentimentResult]:
        return self._history[-limit:]

    def stats(self) -> dict:
        return {
            'analyzed': self._total_analyzed,
            'chats_tracked': len(self._chat_moods),
        }
