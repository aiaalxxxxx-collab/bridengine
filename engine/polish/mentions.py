""""Mentions + Hashtags — @user dropdown, #tag linking."""
import re


class MentionParser:
    MENTION_RE = re.compile(r'@(\w+)')
    HASHTAG_RE = re.compile(r'#(\w+)')

    def parse(self, text):
        mentions = self.MENTION_RE.findall(text)
        hashtags = self.HASHTAG_RE.findall(text)
        return {"mentions": mentions, "hashtags": hashtags}

    def get_spans(self, text):
        spans = []
        for m in self.MENTION_RE.finditer(text):
            spans.append({"type": "mention", "start": m.start(), "end": m.end(), "value": m.group(1)})
        for m in self.HASHTAG_RE.finditer(text):
            spans.append({"type": "hashtag", "start": m.start(), "end": m.end(), "value": m.group(1)})
        return sorted(spans, key=lambda s: s["start"])


class MentionAutocomplete:
    def __init__(self, peers=None):
        self.peers = peers or []

    def suggest(self, partial):
        partial = partial.lower()
        return [p for p in self.peers if p.lower().startswith(partial)][:5]
