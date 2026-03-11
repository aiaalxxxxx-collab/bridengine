"""engine/chat/ux.py - Dungeon 5: UX Labyrinth (Bosses 32-42)"""
from __future__ import annotations
import re, json, time, html as html_mod
from dataclasses import dataclass, field
from typing import Optional
from enum import IntEnum

# -- Boss 32: Custom Theme Painter --
DEFAULT_THEME = {
    'bg': '#0d0d15', 'surface': '#1e1e34', 'primary': '#7c5ce7',
    'text': '#f0f0f5', 'self_bubble': '#7c5ce7', 'other_bubble': '#1e1e34',
}

@dataclass
class ThemeConfig:
    colors: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_THEME))
    wallpaper_path: str = ''
    wallpaper_mode: str = 'stretch'  # stretch | tiled

    def set_color(self, key: str, value: str) -> bool:
        if key not in DEFAULT_THEME:
            return False
        if not re.match(r'^#[0-9a-fA-F]{6}$', value):
            return False
        self.colors[key] = value
        return True

    def set_wallpaper(self, path: str, mode: str = 'stretch') -> bool:
        if mode not in ('stretch', 'tiled'):
            return False
        self.wallpaper_path = path
        self.wallpaper_mode = mode
        return True

    def reset(self):
        self.colors = dict(DEFAULT_THEME)
        self.wallpaper_path = ''
        self.wallpaper_mode = 'stretch'

    def export_json(self) -> str:
        return json.dumps({'colors': self.colors, 'wallpaper': self.wallpaper_path, 'mode': self.wallpaper_mode})

    @classmethod
    def from_json(cls, data: str) -> 'ThemeConfig':
        d = json.loads(data)
        t = cls()
        t.colors = d.get('colors', dict(DEFAULT_THEME))
        t.wallpaper_path = d.get('wallpaper', '')
        t.wallpaper_mode = d.get('mode', 'stretch')
        return t


# -- Boss 33: Link Preview Spider --
URL_REGEX = re.compile(r'https?://\S+')

@dataclass
class LinkPreview:
    url: str
    title: str = ''
    description: str = ''
    image: str = ''

class LinkPreviewExtractor:
    OG_TITLE = re.compile(r'<meta\s+property=["\']og:title["\']\s+content=["\'](.*?)["\']\s*/?>',re.I)
    OG_DESC = re.compile(r'<meta\s+property=["\']og:description["\']\s+content=["\'](.*?)["\']\s*/?>',re.I)
    OG_IMG = re.compile(r'<meta\s+property=["\']og:image["\']\s+content=["\'](.*?)["\']\s*/?>',re.I)

    @staticmethod
    def find_urls(text: str) -> list[str]:
        return URL_REGEX.findall(text)

    @staticmethod
    def parse_og(html: str, url: str) -> LinkPreview:
        lp = LinkPreview(url=url)
        m = LinkPreviewExtractor.OG_TITLE.search(html)
        if m: lp.title = m.group(1)
        m = LinkPreviewExtractor.OG_DESC.search(html)
        if m: lp.description = m.group(1)
        m = LinkPreviewExtractor.OG_IMG.search(html)
        if m: lp.image = m.group(1)
        return lp

    @staticmethod
    def fetch_preview(url: str) -> LinkPreview:
        try:
            import urllib.request
            resp = urllib.request.urlopen(url, timeout=5)
            html = resp.read().decode('utf-8', errors='ignore')[:50000]
            return LinkPreviewExtractor.parse_og(html, url)
        except Exception:
            return LinkPreview(url=url)


# -- Boss 34: Notification Bell --
class NotificationSettings:
    def __init__(self):
        self.enabled: bool = True
        self.preview: bool = True
        self._muted_chats: set[bytes] = set()

    def toggle(self, enabled: bool):
        self.enabled = enabled

    def toggle_preview(self, show: bool):
        self.preview = show

    def mute_chat(self, peer: bytes):
        self._muted_chats.add(peer)

    def unmute_chat(self, peer: bytes):
        self._muted_chats.discard(peer)

    def is_muted(self, peer: bytes) -> bool:
        return peer in self._muted_chats

    def should_notify(self, peer: bytes) -> bool:
        return self.enabled and not self.is_muted(peer)

    @staticmethod
    def send_desktop(title: str, message: str) -> bool:
        try:
            from plyer import notification
            notification.notify(title=title, message=message, timeout=5)
            return True
        except Exception:
            return False


# -- Boss 35: Drag & Drop Catcher --
@dataclass
class DropZone:
    active: bool = False
    accepted_extensions: list[str] = field(default_factory=lambda: [
        '.png','.jpg','.jpeg','.gif','.mp4','.mp3','.pdf','.txt','.zip','.doc','.docx'
    ])

    def activate(self):
        self.active = True

    def deactivate(self):
        self.active = False

    def accept_file(self, path: str) -> bool:
        if not self.active:
            return False
        ext = '.' + path.rsplit('.', 1)[-1].lower() if '.' in path else ''
        return ext in self.accepted_extensions

    def accept_any(self, path: str) -> bool:
        return self.active


# -- Boss 36: Mention Oracle --
MENTION_REGEX = re.compile(r'@(\w+)')

class MentionParser:
    @staticmethod
    def find_mentions(text: str) -> list[str]:
        return MENTION_REGEX.findall(text)

    @staticmethod
    def autocomplete(prefix: str, users: list[str]) -> list[str]:
        p = prefix.lower()
        return [u for u in users if u.lower().startswith(p)]

    @staticmethod
    def highlight_mentions(text: str) -> list[tuple[str, bool]]:
        parts = []
        last = 0
        for m in MENTION_REGEX.finditer(text):
            if m.start() > last:
                parts.append((text[last:m.start()], False))
            parts.append((m.group(0), True))
            last = m.end()
        if last < len(text):
            parts.append((text[last:], False))
        return parts


# -- Boss 37: Hashtag Tracker --
HASHTAG_REGEX = re.compile(r'#(\w+)')

class HashtagTracker:
    def __init__(self):
        self._index: dict[str, list[bytes]] = {}

    @staticmethod
    def find_hashtags(text: str) -> list[str]:
        return HASHTAG_REGEX.findall(text)

    def index_message(self, mid: bytes, text: str):
        for tag in self.find_hashtags(text):
            t = tag.lower()
            if t not in self._index:
                self._index[t] = []
            if mid not in self._index[t]:
                self._index[t].append(mid)

    def search(self, tag: str) -> list[bytes]:
        return list(self._index.get(tag.lower(), []))

    def trending(self, top_n: int = 10) -> list[tuple[str, int]]:
        ranked = sorted(self._index.items(), key=lambda x: len(x[1]), reverse=True)
        return [(tag, len(mids)) for tag, mids in ranked[:top_n]]


# -- Boss 38: Search Engine --
class MessageSearch:
    def __init__(self):
        self._messages: list[dict] = []

    def add_message(self, mid: bytes, peer: bytes, text: str, ts: float = 0):
        self._messages.append({'mid': mid, 'peer': peer, 'text': text, 'ts': ts or time.time()})

    def search(self, query: str, peer: Optional[bytes] = None) -> list[dict]:
        q = query.lower()
        results = []
        for m in self._messages:
            if q in m['text'].lower():
                if peer is None or m['peer'] == peer:
                    results.append(m)
        return results

    def search_count(self, query: str) -> int:
        return len(self.search(query))


# -- Boss 39: Keyboard Ninja --
@dataclass
class KeyboardShortcut:
    key: str
    ctrl: bool = False
    shift: bool = False
    alt: bool = False
    action: str = ''

class ShortcutManager:
    DEFAULT_SHORTCUTS = [
        KeyboardShortcut('n', ctrl=True, action='new_chat'),
        KeyboardShortcut('f', ctrl=True, action='search'),
        KeyboardShortcut('e', ctrl=True, action='emoji_picker'),
        KeyboardShortcut('v', ctrl=True, action='paste'),
        KeyboardShortcut('Escape', action='close'),
        KeyboardShortcut('Enter', action='send'),
    ]

    def __init__(self):
        self._shortcuts = {self._key(s): s for s in self.DEFAULT_SHORTCUTS}

    @staticmethod
    def _key(s: KeyboardShortcut) -> str:
        parts = []
        if s.ctrl: parts.append('ctrl')
        if s.shift: parts.append('shift')
        if s.alt: parts.append('alt')
        parts.append(s.key.lower())
        return '+'.join(parts)

    def handle(self, key: str, ctrl: bool = False, shift: bool = False, alt: bool = False) -> str:
        s = KeyboardShortcut(key=key, ctrl=ctrl, shift=shift, alt=alt)
        k = self._key(s)
        shortcut = self._shortcuts.get(k)
        return shortcut.action if shortcut else ''

    def register(self, key: str, action: str, ctrl: bool = False, shift: bool = False, alt: bool = False):
        s = KeyboardShortcut(key=key, ctrl=ctrl, shift=shift, alt=alt, action=action)
        self._shortcuts[self._key(s)] = s

    def list_shortcuts(self) -> list[KeyboardShortcut]:
        return list(self._shortcuts.values())


# -- Boss 40: Unread Badge Counter --
class UnreadCounter:
    def __init__(self):
        self._counts: dict[bytes, int] = {}

    def increment(self, peer: bytes, n: int = 1):
        self._counts[peer] = self._counts.get(peer, 0) + n

    def get_count(self, peer: bytes) -> int:
        return self._counts.get(peer, 0)

    def mark_read(self, peer: bytes):
        self._counts.pop(peer, None)

    def total_unread(self) -> int:
        return sum(self._counts.values())

    def get_unread_peers(self) -> list[bytes]:
        return [p for p, c in self._counts.items() if c > 0]


# -- Boss 41: Text Formatter --
class TextFormatter:
    COMBINED = re.compile(
        r'(\*\*(.+?)\*\*)'
        r'|(__(.+?)__)'
        r'|(~~(.+?)~~)'
        r'|(`(.+?)`)'
        r'|(\*(.+?)\*)'
        r'|(_(.+?)_)'
    )
    _GROUP_MAP = [(2,'bold'),(4,'bold'),(6,'strike'),(8,'code'),(10,'italic'),(12,'italic')]

    @staticmethod
    def parse(text):
        spans = []
        last = 0
        for m in TextFormatter.COMBINED.finditer(text):
            if m.start() > last:
                spans.append((text[last:m.start()], 'plain'))
            for gi, style in TextFormatter._GROUP_MAP:
                if m.group(gi) is not None:
                    spans.append((m.group(gi), style))
                    break
            last = m.end()
        if last < len(text):
            spans.append((text[last:], 'plain'))
        return spans

    @staticmethod
    def to_html(text):
        spans = TextFormatter.parse(text)
        tags = {'bold': 'b', 'italic': 'i', 'code': 'code', 'strike': 's', 'plain': None}
        parts = []
        for content, style in spans:
            esc = html_mod.escape(content)
            tag = tags.get(style)
            if tag:
                parts.append(f'<{tag}>{esc}</{tag}>')
            else:
                parts.append(esc)
        return ''.join(parts)


class ChatExporter:
    @staticmethod
    def to_json(messages: list[dict]) -> str:
        return json.dumps(messages, indent=2, default=str)

    @staticmethod
    def to_txt(messages: list[dict]) -> str:
        lines = []
        for m in messages:
            ts = m.get('ts', '')
            sender = m.get('sender', 'Unknown')
            text = m.get('text', '')
            lines.append(f'[{ts}] {sender}: {text}')
        return '\n'.join(lines)

    @staticmethod
    def to_html(messages: list[dict], title: str = 'Chat Export') -> str:
        rows = []
        for m in messages:
            ts = html_mod.escape(str(m.get('ts', '')))
            sender = html_mod.escape(str(m.get('sender', 'Unknown')))
            text = html_mod.escape(str(m.get('text', '')))
            rows.append(f'<tr><td>{ts}</td><td><b>{sender}</b></td><td>{text}</td></tr>')
        body = '\n'.join(rows)
        return f'<html><head><title>{html_mod.escape(title)}</title></head><body><h1>{html_mod.escape(title)}</h1><table>{body}</table></body></html>'

    @staticmethod
    def export(messages: list[dict], fmt: str = 'json') -> str:
        if fmt == 'json': return ChatExporter.to_json(messages)
        if fmt == 'txt': return ChatExporter.to_txt(messages)
        if fmt == 'html': return ChatExporter.to_html(messages)
        raise ValueError(f'Unknown format: {fmt}')
