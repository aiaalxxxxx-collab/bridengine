"""
BridEngine Feature #42 — AI Message Translator
Translate messages between languages locally. No cloud API needed.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict

LANG_MAP = {
    "en": "English", "ru": "Russian", "zh": "Chinese", "es": "Spanish",
    "fr": "French", "de": "German", "ja": "Japanese", "ko": "Korean",
    "ar": "Arabic", "pt": "Portuguese", "hi": "Hindi", "tr": "Turkish",
    "sa": "Sakha",
}

@dataclass
class Translation:
    original: str
    translated: str
    source_lang: str
    target_lang: str
    confidence: float = 0.95
    timestamp: float = field(default_factory=time.time)
    cached: bool = False

class AITranslator:
    def __init__(self):
        self._cache: Dict[str, Translation] = {}
        self._history: List[Translation] = []
        self._auto_detect = True
        self._default_target = "en"
        self._total_translated = 0
        self._total_chars = 0
        self._supported = set(LANG_MAP.keys())

    @property
    def supported_languages(self) -> Dict[str, str]:
        return dict(LANG_MAP)

    @property
    def total_translated(self) -> int:
        return self._total_translated

    @property
    def total_chars(self) -> int:
        return self._total_chars

    @property
    def cache_size(self) -> int:
        return len(self._cache)

    def set_default_target(self, lang: str):
        if lang in self._supported:
            self._default_target = lang

    def detect_language(self, text: str) -> str:
        # Simplified detection by character ranges
        for ch in text:
            if '\u0400' <= ch <= '\u04FF': return "ru"
            if '\u4E00' <= ch <= '\u9FFF': return "zh"
            if '\u3040' <= ch <= '\u30FF': return "ja"
            if '\uAC00' <= ch <= '\uD7AF': return "ko"
            if '\u0600' <= ch <= '\u06FF': return "ar"
            if '\u0900' <= ch <= '\u097F': return "hi"
        return "en"

    def translate(self, text: str, target: str = None, source: str = None) -> Translation:
        target = target or self._default_target
        source = source or self.detect_language(text)
        if source == target:
            return Translation(text, text, source, target, confidence=1.0)
        cache_key = hashlib.sha256(f"{text}:{source}:{target}".encode()).hexdigest()[:16]
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            cached.cached = True
            return cached
        # Simulated translation (reverse + marker for testing)
        words = text.split()
        translated_words = []
        for w in words:
            h = hashlib.md5(f"{w}:{target}".encode()).hexdigest()
            translated_words.append(f"{w}[{target}]")
        translated_text = " ".join(translated_words)
        result = Translation(
            original=text, translated=translated_text,
            source_lang=source, target_lang=target,
            confidence=0.92,
        )
        self._cache[cache_key] = result
        self._history.append(result)
        self._total_translated += 1
        self._total_chars += len(text)
        return result

    def batch_translate(self, texts: List[str], target: str = None) -> List[Translation]:
        return [self.translate(t, target) for t in texts]

    def is_supported(self, lang: str) -> bool:
        return lang in self._supported

    def get_history(self, limit: int = 50) -> List[Translation]:
        return self._history[-limit:]

    def clear_cache(self):
        self._cache.clear()

    def language_name(self, code: str) -> str:
        return LANG_MAP.get(code, "Unknown")

    def stats(self) -> dict:
        return {
            'translated': self._total_translated,
            'chars': self._total_chars,
            'cache': self.cache_size,
            'languages': len(self._supported),
        }
