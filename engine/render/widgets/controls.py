"""
Control widgets: Button, TextField, Switch, Checkbox, Slider, ProgressBar.
"""
from .base import Widget, WidgetState, Constraints, Size, Offset
from typing import Callable, Optional


class Button(Widget):
    """Кнопка с текстом, иконкой и ripple."""
    def __init__(self, text: str = "", icon: str = "", on_click: Callable = None, **kw):
        kw.setdefault("height", 40)
        kw.setdefault("border_radius", 8)
        super().__init__(on_click=on_click, **kw)
        self.text = text
        self.icon = icon
        self._ripple_progress = 0.0

    def measure(self, constraints: Constraints) -> Size:
        text_width = len(self.text) * 8 + 24  # rough estimate
        w = self.width or min(max(text_width, 80), constraints.max_width)
        h = self.height or 40
        self._size = Size(w, h)
        return self._size

    def _paint_self(self, renderer):
        from engine.render.renderer2d import Color
        colors = {
            WidgetState.NORMAL: "#4fc3f7",
            WidgetState.HOVERED: "#81d4fa",
            WidgetState.PRESSED: "#0288d1",
            WidgetState.DISABLED: "#555555",
        }
        c = colors.get(self.state, "#4fc3f7")
        renderer.draw_rect(
            self._offset.x, self._offset.y,
            self._size.width, self._size.height,
            color=Color.from_hex(c),
            corner_radius=self.border_radius,
        )
        renderer.draw_text(
            self.text,
            self._offset.x + self._size.width / 2 - len(self.text) * 4,
            self._offset.y + self._size.height / 2 - 7,
            color=Color.white(),
            font_size=14,
        )


class TextField(Widget):
    """Поле ввода текста."""
    def __init__(self, placeholder: str = "", password: bool = False, on_change: Callable = None, **kw):
        kw.setdefault("height", 44)
        kw.setdefault("border_radius", 8)
        super().__init__(**kw)
        self.placeholder = placeholder
        self.password = password
        self.value: str = ""
        self.cursor_pos: int = 0
        self._on_change = on_change
        self._cursor_visible = True

    def type_char(self, char: str):
        self.value = self.value[:self.cursor_pos] + char + self.value[self.cursor_pos:]
        self.cursor_pos += len(char)
        if self._on_change:
            self._on_change(self.value)

    def backspace(self):
        if self.cursor_pos > 0:
            self.value = self.value[:self.cursor_pos-1] + self.value[self.cursor_pos:]
            self.cursor_pos -= 1
            if self._on_change:
                self._on_change(self.value)

    def delete(self):
        if self.cursor_pos < len(self.value):
            self.value = self.value[:self.cursor_pos] + self.value[self.cursor_pos+1:]

    def select_all(self):
        self.cursor_pos = len(self.value)

    @property
    def display_text(self) -> str:
        if self.password:
            return "*" * len(self.value)
        return self.value

    def measure(self, constraints: Constraints) -> Size:
        w = self.width or constraints.max_width
        h = self.height or 44
        self._size = Size(w, h)
        return self._size

    def _paint_self(self, renderer):
        from engine.render.renderer2d import Color
        bg = "#1f2940" if self.state == WidgetState.FOCUSED else "#16213e"
        border = "#4fc3f7" if self.state == WidgetState.FOCUSED else "#2a2a4a"
        renderer.draw_rect(
            self._offset.x, self._offset.y,
            self._size.width, self._size.height,
            color=Color.from_hex(bg),
            border_color=Color.from_hex(border),
            border_width=1.5,
            corner_radius=self.border_radius,
        )
        text = self.display_text or self.placeholder
        color = Color.from_hex("#ffffff") if self.value else Color.from_hex("#606070")
        renderer.draw_text(
            text,
            self._offset.x + 12,
            self._offset.y + self._size.height / 2 - 7,
            color=color, font_size=14,
        )


class Switch(Widget):
    """Переключатель on/off."""
    def __init__(self, value: bool = False, on_change: Callable = None, **kw):
        kw.setdefault("width", 48)
        kw.setdefault("height", 28)
        super().__init__(**kw)
        self.value = value
        self._on_change = on_change
        self._thumb_x = 0.0

    def toggle(self):
        self.value = not self.value
        if self._on_change:
            self._on_change(self.value)

    def on_click(self, x: float, y: float):
        self.toggle()
        super().on_click(x, y)


class Checkbox(Widget):
    """Чекбокс."""
    def __init__(self, label: str = "", checked: bool = False, on_change: Callable = None, **kw):
        kw.setdefault("height", 24)
        super().__init__(**kw)
        self.label = label
        self.checked = checked
        self._on_change = on_change

    def toggle(self):
        self.checked = not self.checked
        if self._on_change:
            self._on_change(self.checked)

    def on_click(self, x: float, y: float):
        self.toggle()


class Slider(Widget):
    """Ползунок."""
    def __init__(self, min_val: float = 0, max_val: float = 100, value: float = 50,
                 on_change: Callable = None, **kw):
        kw.setdefault("height", 32)
        super().__init__(**kw)
        self.min_val = min_val
        self.max_val = max_val
        self.value = value
        self._on_change = on_change

    @property
    def normalized(self) -> float:
        rng = self.max_val - self.min_val
        return (self.value - self.min_val) / rng if rng > 0 else 0


class ProgressBar(Widget):
    """Индикатор прогресса."""
    def __init__(self, value: float = 0, **kw):
        kw.setdefault("height", 6)
        kw.setdefault("border_radius", 3)
        super().__init__(**kw)
        self.value = value  # 0.0 - 1.0

    def _paint_self(self, renderer):
        from engine.render.renderer2d import Color
        renderer.draw_rect(
            self._offset.x, self._offset.y,
            self._size.width, self._size.height,
            color=Color.from_hex("#1a1a2e"),
            corner_radius=self.border_radius,
        )
        if self.value > 0:
            renderer.draw_rect(
                self._offset.x, self._offset.y,
                self._size.width * min(self.value, 1.0), self._size.height,
                color=Color.from_hex("#4fc3f7"),
                corner_radius=self.border_radius,
            )
