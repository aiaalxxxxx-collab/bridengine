"""
Dialog, BottomSheet, Snackbar, Tooltip.
"""
from .base import Widget, Constraints, Size, Offset
from typing import Callable, Optional
import time


class Dialog(Widget):
    """Модальный диалог."""
    def __init__(self, title: str = "", content: Widget = None,
                 on_confirm: Callable = None, on_cancel: Callable = None, **kw):
        kw.setdefault("width", 400)
        kw.setdefault("border_radius", 16)
        super().__init__(**kw)
        self.title = title
        self.is_open = False
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        if content:
            self.add_child(content)

    def open(self):
        self.is_open = True
        self.visible = True

    def close(self):
        self.is_open = False
        self.visible = False

    def confirm(self):
        if self._on_confirm:
            self._on_confirm()
        self.close()

    def cancel(self):
        if self._on_cancel:
            self._on_cancel()
        self.close()


class BottomSheet(Widget):
    """Выезжающая панель снизу."""
    def __init__(self, content: Widget = None, **kw):
        kw.setdefault("border_radius", 20)
        super().__init__(**kw)
        self.is_open = False
        self.sheet_y: float = 0
        if content:
            self.add_child(content)

    def open(self):
        self.is_open = True
        self.visible = True

    def close(self):
        self.is_open = False
        self.visible = False


class Snackbar(Widget):
    """Уведомление внизу экрана (auto-dismiss)."""
    def __init__(self, message: str = "", duration_ms: float = 3000, **kw):
        kw.setdefault("height", 48)
        kw.setdefault("border_radius", 8)
        super().__init__(**kw)
        self.message = message
        self.duration_ms = duration_ms
        self._show_time: float = 0
        self.is_visible = False

    def show(self, message: str = None):
        if message:
            self.message = message
        self.is_visible = True
        self._show_time = time.monotonic()
        self.visible = True

    def update(self, dt_ms: float):
        if self.is_visible:
            elapsed = (time.monotonic() - self._show_time) * 1000
            if elapsed >= self.duration_ms:
                self.is_visible = False
                self.visible = False


class Tooltip(Widget):
    """Подсказка при наведении."""
    def __init__(self, text: str = "", **kw):
        kw.setdefault("border_radius", 4)
        super().__init__(**kw)
        self.text = text
        self.visible = False

    def show_at(self, x: float, y: float):
        self._offset.x = x
        self._offset.y = y
        self.visible = True

    def hide(self):
        self.visible = False
