"""DUNGEON 9: PRODUCT ASSEMBLY - Boss 38: BRIDBROWSER ASSEMBLY."""

import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class NavigationAction(Enum):
    BACK = "back"
    FORWARD = "forward"
    REFRESH = "refresh"
    HOME = "home"
    STOP = "stop"


@dataclass
class HistoryEntry:
    """Browser history entry."""
    url: str
    title: str = ""
    timestamp: float = field(default_factory=time.time)
    visit_count: int = 1


@dataclass
class Bookmark:
    """Browser bookmark."""
    url: str
    title: str
    folder: str = "Bookmarks"
    created: float = field(default_factory=time.time)
    icon_url: str = ""


@dataclass
class Cookie:
    """HTTP cookie."""
    name: str
    value: str
    domain: str
    path: str = "/"
    expires: float = 0.0
    secure: bool = False
    http_only: bool = False

    @property
    def is_expired(self) -> bool:
        if self.expires == 0:
            return False  # session cookie
        return time.time() > self.expires

    @property
    def is_session(self) -> bool:
        return self.expires == 0


@dataclass
class Download:
    """Download item."""
    url: str
    filename: str
    total_bytes: int = 0
    downloaded_bytes: int = 0
    status: str = "pending"  # pending, downloading, paused, complete, failed

    @property
    def progress(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return self.downloaded_bytes / self.total_bytes

    @property
    def progress_percent(self) -> int:
        return int(self.progress * 100)

    @property
    def is_complete(self) -> bool:
        return self.status == "complete"

    def pause(self):
        if self.status == "downloading":
            self.status = "paused"

    def resume(self):
        if self.status == "paused":
            self.status = "downloading"


class AdBlocker:
    """Simple CSS selector + URL-based ad blocker."""

    def __init__(self):
        self._url_filters: List[str] = []
        self._css_selectors: List[str] = []
        self._enabled = True
        self._blocked_count = 0

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def toggle(self):
        self._enabled = not self._enabled

    def add_url_filter(self, pattern: str):
        self._url_filters.append(pattern)

    def add_css_selector(self, selector: str):
        self._css_selectors.append(selector)

    def should_block_url(self, url: str) -> bool:
        if not self._enabled:
            return False
        for pattern in self._url_filters:
            if pattern in url:
                self._blocked_count += 1
                return True
        return False

    @property
    def blocked_count(self) -> int:
        return self._blocked_count

    @property
    def filter_count(self) -> int:
        return len(self._url_filters) + len(self._css_selectors)


@dataclass
class Tab:
    """Browser tab."""
    tab_id: int
    url: str = "about:blank"
    title: str = "New Tab"
    is_loading: bool = False
    is_secure: bool = False
    favicon_url: str = ""
    _can_go_back: bool = False
    _can_go_forward: bool = False

    @property
    def can_go_back(self) -> bool:
        return self._can_go_back

    @property
    def can_go_forward(self) -> bool:
        return self._can_go_forward

    @property
    def display_title(self) -> str:
        if self.is_loading:
            return "Loading..."
        return self.title or self.url


class TabBar:
    """Multi-tab management."""

    def __init__(self):
        self._tabs: Dict[int, Tab] = {}
        self._active_id: Optional[int] = None
        self._next_id = 1

    def new_tab(self, url: str = "about:blank") -> Tab:
        tab = Tab(tab_id=self._next_id, url=url)
        self._tabs[tab.tab_id] = tab
        self._active_id = tab.tab_id
        self._next_id += 1
        return tab

    def close_tab(self, tab_id: int):
        if tab_id in self._tabs:
            del self._tabs[tab_id]
            if self._active_id == tab_id:
                if self._tabs:
                    self._active_id = list(self._tabs.keys())[-1]
                else:
                    self._active_id = None

    def switch_to(self, tab_id: int):
        if tab_id in self._tabs:
            self._active_id = tab_id

    @property
    def active_tab(self) -> Optional[Tab]:
        if self._active_id is not None:
            return self._tabs.get(self._active_id)
        return None

    @property
    def tab_count(self) -> int:
        return len(self._tabs)

    @property
    def all_tabs(self) -> List[Tab]:
        return list(self._tabs.values())


class AddressBar:
    """URL input with autocomplete."""

    def __init__(self):
        self._text = ""
        self._suggestions: List[str] = []
        self._is_focused = False

    @property
    def text(self) -> str:
        return self._text

    def set_text(self, text: str):
        self._text = text

    def focus(self):
        self._is_focused = True

    def blur(self):
        self._is_focused = False
        self._suggestions.clear()

    @property
    def is_focused(self) -> bool:
        return self._is_focused

    def normalize_url(self, input_text: str) -> str:
        text = input_text.strip()
        if not text:
            return ""
        if text.startswith("http://") or text.startswith("https://"):
            return text
        if "." in text and " " not in text:
            return "https://" + text
        return f"https://search.bridnet.dev/?q={text.replace(' ', '+')}"

    def get_suggestions(self, history: List[HistoryEntry]) -> List[str]:
        query = self._text.lower()
        if not query:
            return []
        matches = []
        for entry in history:
            if query in entry.url.lower() or query in entry.title.lower():
                matches.append(entry.url)
        return matches[:5]


class NavigationController:
    """Back/forward/refresh navigation."""

    def __init__(self):
        self._back_stack: List[str] = []
        self._forward_stack: List[str] = []
        self._current_url: str = ""

    def navigate(self, url: str):
        if self._current_url:
            self._back_stack.append(self._current_url)
        self._current_url = url
        self._forward_stack.clear()

    def go_back(self) -> Optional[str]:
        if not self._back_stack:
            return None
        self._forward_stack.append(self._current_url)
        self._current_url = self._back_stack.pop()
        return self._current_url

    def go_forward(self) -> Optional[str]:
        if not self._forward_stack:
            return None
        self._back_stack.append(self._current_url)
        self._current_url = self._forward_stack.pop()
        return self._current_url

    @property
    def current_url(self) -> str:
        return self._current_url

    @property
    def can_go_back(self) -> bool:
        return len(self._back_stack) > 0

    @property
    def can_go_forward(self) -> bool:
        return len(self._forward_stack) > 0


class DevTools:
    """Basic developer tools."""

    def __init__(self):
        self._console_logs: List[dict] = []
        self._network_requests: List[dict] = []
        self._is_open = False

    def open(self):
        self._is_open = True

    def close(self):
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    def console_log(self, level: str, message: str):
        self._console_logs.append({
            "level": level,
            "message": message,
            "timestamp": time.time()
        })

    def log_request(self, method: str, url: str, status: int = 200,
                    size: int = 0, duration_ms: float = 0):
        self._network_requests.append({
            "method": method, "url": url,
            "status": status, "size": size,
            "duration_ms": duration_ms,
        })

    @property
    def console_count(self) -> int:
        return len(self._console_logs)

    @property
    def request_count(self) -> int:
        return len(self._network_requests)

    @property
    def error_count(self) -> int:
        return sum(1 for log in self._console_logs if log["level"] == "error")


class PrivacySettings:
    """Privacy and tracking protection."""

    def __init__(self):
        self.do_not_track = True
        self.block_third_party_cookies = True
        self.clear_on_exit = False
        self.telemetry_enabled = False


class BridBrowserApp:
    """BridBrowser Application."""

    VERSION = "1.0.0"
    APP_NAME = "BridBrowser"
    HOME_URL = "https://start.bridnet.dev"

    def __init__(self):
        self.tab_bar = TabBar()
        self.address_bar = AddressBar()
        self.navigation = NavigationController()
        self.ad_blocker = AdBlocker()
        self.dev_tools = DevTools()
        self.privacy = PrivacySettings()
        self._bookmarks: List[Bookmark] = []
        self._history: List[HistoryEntry] = []
        self._downloads: List[Download] = []
        self._cookies: Dict[str, Cookie] = {}
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self):
        self._running = True
        self.tab_bar.new_tab(self.HOME_URL)

    def stop(self):
        self._running = False

    def navigate_to(self, url: str):
        normalized = self.address_bar.normalize_url(url)
        self.navigation.navigate(normalized)
        self.address_bar.set_text(normalized)
        tab = self.tab_bar.active_tab
        if tab:
            tab.url = normalized
            tab.is_loading = True
        self._add_history(normalized)

    def _add_history(self, url: str, title: str = ""):
        for entry in self._history:
            if entry.url == url:
                entry.visit_count += 1
                entry.timestamp = time.time()
                return
        self._history.append(HistoryEntry(url=url, title=title))

    def add_bookmark(self, url: str, title: str, folder: str = "Bookmarks") -> Bookmark:
        bm = Bookmark(url=url, title=title, folder=folder)
        self._bookmarks.append(bm)
        return bm

    def search_history(self, query: str) -> List[HistoryEntry]:
        q = query.lower()
        return [e for e in self._history if q in e.url.lower() or q in e.title.lower()]

    def start_download(self, url: str, filename: str, size: int = 0) -> Download:
        dl = Download(url=url, filename=filename, total_bytes=size, status="downloading")
        self._downloads.append(dl)
        return dl

    def set_cookie(self, cookie: Cookie):
        key = f"{cookie.domain}:{cookie.name}"
        self._cookies[key] = cookie

    def get_cookies(self, domain: str) -> List[Cookie]:
        return [c for c in self._cookies.values() 
                if c.domain == domain and not c.is_expired]

    @property
    def bookmark_count(self) -> int:
        return len(self._bookmarks)

    @property
    def history_count(self) -> int:
        return len(self._history)

    @property
    def download_count(self) -> int:
        return len(self._downloads)

    @property
    def version_info(self) -> str:
        return f"{self.APP_NAME} v{self.VERSION}"
