"""
NavigationBar, Sidebar, TabBar.
"""
from .base import Widget, Constraints, Size, Offset
from typing import Callable, List, Optional
from dataclasses import dataclass


@dataclass
class NavItem:
    label: str = ""
    icon: str = ""
    badge: str = ""


class NavigationBar(Widget):
    """Нижняя навигация (как в мобильных)."""
    def __init__(self, items: List[NavItem] = None, on_select: Callable = None, **kw):
        kw.setdefault("height", 56)
        super().__init__(**kw)
        self.items = items or []
        self.selected_index: int = 0
        self._on_select = on_select

    def select(self, index: int):
        if 0 <= index < len(self.items):
            self.selected_index = index
            if self._on_select:
                self._on_select(index)

    def measure(self, constraints: Constraints) -> Size:
        self._size = Size(constraints.max_width, self.height or 56)
        return self._size


class Sidebar(Widget):
    """Боковая панель (как в Telegram Desktop)."""
    def __init__(self, width: float = 300, **kw):
        kw["width"] = width
        super().__init__(**kw)
        self.is_open = True

    def toggle(self):
        self.is_open = not self.is_open
        self.visible = self.is_open

    def measure(self, constraints: Constraints) -> Size:
        w = self.width if self.is_open else 0
        self._size = Size(w, constraints.max_height)
        return self._size


class TabBar(Widget):
    """Вкладки (для BridBrowser)."""
    def __init__(self, tabs: List[str] = None, on_select: Callable = None, **kw):
        kw.setdefault("height", 40)
        super().__init__(**kw)
        self.tabs = tabs or []
        self.selected_index: int = 0
        self._on_select = on_select

    def add_tab(self, label: str):
        self.tabs.append(label)

    def remove_tab(self, index: int):
        if 0 <= index < len(self.tabs):
            self.tabs.pop(index)
            if self.selected_index >= len(self.tabs):
                self.selected_index = max(0, len(self.tabs) - 1)

    def select(self, index: int):
        if 0 <= index < len(self.tabs):
            self.selected_index = index
            if self._on_select:
                self._on_select(index)

    @property
    def tab_count(self) -> int:
        return len(self.tabs)
