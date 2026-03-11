"""
Widget base class.
measure() -> layout() -> paint() + hit_test() + state
"""
from typing import Any, Callable, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
import uuid


class WidgetState(Enum):
    NORMAL = auto()
    HOVERED = auto()
    PRESSED = auto()
    FOCUSED = auto()
    DISABLED = auto()


@dataclass
class Constraints:
    """Layout constraints (min/max width/height)."""
    min_width: float = 0
    min_height: float = 0
    max_width: float = float("inf")
    max_height: float = float("inf")


@dataclass
class Size:
    width: float = 0
    height: float = 0


@dataclass
class Offset:
    x: float = 0
    y: float = 0


class Widget:
    """
    Базовый виджет.
    Lifecycle: measure(constraints) -> layout(offset) -> paint(renderer)
    """

    def __init__(self, **kwargs):
        self.id: str = str(uuid.uuid4())[:8]
        self.state: WidgetState = WidgetState.NORMAL
        self.visible: bool = kwargs.get("visible", True)
        self.opacity: float = kwargs.get("opacity", 1.0)
        self.enabled: bool = kwargs.get("enabled", True)
        self.tooltip: str = kwargs.get("tooltip", "")

        # Layout
        self._size = Size()
        self._offset = Offset()
        self._constraints = Constraints()

        # Styling
        self.width: Optional[float] = kwargs.get("width")
        self.height: Optional[float] = kwargs.get("height")
        self.margin: float = kwargs.get("margin", 0)
        self.padding: float = kwargs.get("padding", 0)
        self.bg_color: str = kwargs.get("bg_color", "")
        self.border_radius: float = kwargs.get("border_radius", 0)
        self.border_color: str = kwargs.get("border_color", "")
        self.border_width: float = kwargs.get("border_width", 0)

        # Events
        self._on_click: Optional[Callable] = kwargs.get("on_click")
        self._on_hover: Optional[Callable] = kwargs.get("on_hover")
        self._children: List["Widget"] = []
        self._parent: Optional["Widget"] = None
        self._dirty: bool = True

    def add_child(self, child: "Widget") -> "Widget":
        child._parent = self
        self._children.append(child)
        self._dirty = True
        return self

    def remove_child(self, child: "Widget"):
        if child in self._children:
            child._parent = None
            self._children.remove(child)
            self._dirty = True

    @property
    def children(self) -> List["Widget"]:
        return self._children

    def measure(self, constraints: Constraints) -> Size:
        """Определить размер виджета."""
        self._constraints = constraints
        w = self.width or constraints.max_width
        h = self.height or 0
        if self._children:
            child_h = sum(c.measure(constraints).height for c in self._children)
            h = max(h, child_h)
        self._size = Size(
            min(max(w, constraints.min_width), constraints.max_width),
            min(max(h, constraints.min_height), constraints.max_height),
        )
        return self._size

    def layout(self, offset: Offset) -> None:
        """Расположить виджет."""
        self._offset = offset
        y = offset.y + self.padding
        for child in self._children:
            child.layout(Offset(offset.x + self.padding, y))
            y += child._size.height

    def paint(self, renderer) -> None:
        """Нарисовать виджет."""
        if not self.visible or self.opacity <= 0:
            return
        self._paint_self(renderer)
        for child in self._children:
            child.paint(renderer)

    def _paint_self(self, renderer) -> None:
        """Рисование самого виджета (переопредели в наследнике)."""
        if self.bg_color:
            from engine.render.renderer2d import Color
            renderer.draw_rect(
                self._offset.x, self._offset.y,
                self._size.width, self._size.height,
                color=Color.from_hex(self.bg_color),
                corner_radius=self.border_radius,
                opacity=self.opacity,
            )

    def hit_test(self, x: float, y: float) -> Optional["Widget"]:
        """Проверка попадания клика."""
        if not self.visible or not self.enabled:
            return None
        ox, oy = self._offset.x, self._offset.y
        if ox <= x <= ox + self._size.width and oy <= y <= oy + self._size.height:
            for child in reversed(self._children):
                hit = child.hit_test(x, y)
                if hit:
                    return hit
            return self
        return None

    def on_click(self, x: float, y: float):
        if self._on_click:
            self._on_click(self)

    def on_hover_enter(self):
        self.state = WidgetState.HOVERED
        if self._on_hover:
            self._on_hover(self, True)

    def on_hover_exit(self):
        self.state = WidgetState.NORMAL
        if self._on_hover:
            self._on_hover(self, False)

    def mark_dirty(self):
        self._dirty = True
        if self._parent:
            self._parent.mark_dirty()

    @property
    def size(self) -> Size:
        return self._size

    @property
    def offset(self) -> Offset:
        return self._offset

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.id}, size={self._size.width:.0f}x{self._size.height:.0f})"
