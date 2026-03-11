"""
BridEngine Feature #45 — AI Summary Bot
Summarize long conversations, articles, shared documents.
"""
import time, hashlib, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class Summary:
    summary_id: str
    original_length: int
    summary_length: int
    text: str
    key_points: List[str] = field(default_factory=list)
    compression_ratio: float = 0.0
    timestamp: float = field(default_factory=time.time)

class AISummarizer:
    def __init__(self, max_summary_words: int = 100):
        self._max_words = max_summary_words
        self._summaries: List[Summary] = []
        self._total_summarized = 0
        self._total_input_chars = 0
        self._total_output_chars = 0

    @property
    def total_summarized(self) -> int:
        return self._total_summarized

    @property
    def avg_compression(self) -> float:
        if not self._summaries:
            return 0.0
        return sum(s.compression_ratio for s in self._summaries) / len(self._summaries)

    def summarize(self, text: str, max_words: int = None) -> Summary:
        limit = max_words or self._max_words
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        scored = []
        word_freq = {}
        all_words = text.lower().split()
        for w in all_words:
            word_freq[w] = word_freq.get(w, 0) + 1
        for sent in sentences:
            score = sum(word_freq.get(w.lower(), 0) for w in sent.split())
            scored.append((score, sent))
        scored.sort(key=lambda x: x[0], reverse=True)
        summary_sentences = []
        word_count = 0
        for score, sent in scored:
            words = sent.split()
            if word_count + len(words) > limit:
                break
            summary_sentences.append(sent)
            word_count += len(words)
        summary_text = ". ".join(summary_sentences) + "." if summary_sentences else text[:200]
        key_points = [s for _, s in scored[:5]]
        sid = hashlib.sha256(text[:100].encode()).hexdigest()[:12]
        ratio = len(summary_text) / max(len(text), 1)
        s = Summary(
            summary_id=sid, original_length=len(text),
            summary_length=len(summary_text), text=summary_text,
            key_points=key_points, compression_ratio=round(ratio, 3),
        )
        self._summaries.append(s)
        self._total_summarized += 1
        self._total_input_chars += len(text)
        self._total_output_chars += len(summary_text)
        return s

    def summarize_chat(self, messages: List[Dict[str, str]], max_words: int = None) -> Summary:
        combined = "\n".join(f"{m.get('sender','?')}: {m.get('text','')}" for m in messages)
        return self.summarize(combined, max_words)

    def get_key_points(self, text: str, count: int = 5) -> List[str]:
        s = self.summarize(text)
        return s.key_points[:count]

    def history(self, limit: int = 20) -> List[Summary]:
        return self._summaries[-limit:]

    def stats(self) -> dict:
        return {
            'summarized': self._total_summarized,
            'input_chars': self._total_input_chars,
            'output_chars': self._total_output_chars,
            'avg_compression': round(self.avg_compression, 3),
        }
