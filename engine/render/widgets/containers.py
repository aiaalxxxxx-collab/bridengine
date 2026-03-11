"""
Container widgets: Row, Column, Stack, ScrollView, Padding, Center, Expanded.
"""
from .base import Widget, Constraints, Size, Offset
from typing import List, Optional


class Row(Widget):
    """Горизонтальный layout."""
    def __init__(self, children: List[Widget] = None, spacing: float = 8, **kw):
        super().__init__(**kw)
        self.spacing = spacing
        for c in (children or []):
            self.add_child(c)

    def measure(self, constraints: Constraints) -> Size:
        self._constraints = constraints
        total_w, max_h = 0.0, 0.0
        for i, child in enumerate(self._children):
            cs = child.measure(Constraints(max_width=constraints.max_width, max_height=constraints.max_height))
            total_w += cs.width + (self.spacing if i > 0 else 0)
            max_h = max(max_h, cs.height)
        self._size = Size(
            min(max(total_w, constraints.min_width), constraints.max_width),
            min(max(max_h, constraints.min_height), constraints.max_height),
        )
        return self._size

    def layout(self, offset: Offset):
        self._offset = offset
        x = offset.x + self.padding
        for i, child in enumerate(self._children):
            child.layout(Offset(x, offset.y + self.padding))
            x += child._size.width + self.spacing


class Column(Widget):
    """Вертикальный layout."""
    def __init__(self, children: List[Widget] = None, spacing: float = 8, **kw):
        super().__init__(**kw)
        self.spacing = spacing
        for c in (children or []):
            self.add_child(c)

    def measure(self, constraints: Constraints) -> Size:
        self._constraints = constraints
        max_w, total_h = 0.0, 0.0
        for i, child in enumerate(self._children):
            cs = child.measure(Constraints(max_width=constraints.max_width, max_height=constraints.max_height))
            max_w = max(max_w, cs.width)
            total_h += cs.height + (self.spacing if i > 0 else 0)
        self._size = Size(
            min(max(max_w, constraints.min_width), constraints.max_width),
            min(max(total_h, constraints.min_height), constraints.max_height),
        )
        return self._size

    def layout(self, offset: Offset):
        self._offset = offset
        y = offset.y + self.padding
        for child in self._children:
            child.layout(Offset(offset.x + self.padding, y))
            y += child._size.height + self.spacing


class Stack(Widget):
    """Виджеты один поверх другого (z-order по порядку добавления)."""
    def measure(self, constraints: Constraints) -> Size:
        self._constraints = constraints
        max_w, max_h = 0.0, 0.0
        for child in self._children:
            cs = child.measure(constraints)
            max_w = max(max_w, cs.width)
            max_h = max(max_h, cs.height)
        self._size = Size(
            min(max(max_w, constraints.min_width), constraints.max_width),
            min(max(max_h, constraints.min_height), constraints.max_height),
        )
        return self._size

    def layout(self, offset: Offset):
        self._offset = offset
        for child in self._children:
            child.layout(offset)


class ScrollView(Widget):
    """Скроллируемый контейнер с виртуальным viewport."""
    def __init__(self, child: Widget = None, **kw):
        super().__init__(**kw)
        self.scroll_y: float = 0
        self.content_height: float = 0
        self._momentum: float = 0
        if child:
            self.add_child(child)

    def measure(self, constraints: Constraints) -> Size:
        self._constraints = constraints
        h = self.height or constraints.max_height
        if self._children:
            cs = self._children[0].measure(Constraints(
                max_width=constraints.max_width, max_height=float("inf")
            ))
            self.content_height = cs.height
        self._size = Size(constraints.max_width, min(h, constraints.max_height))
        return self._size

    def layout(self, offset: Offset):
        self._offset = offset
        if self._children:
            self._children[0].layout(Offset(offset.x, offset.y - self.scroll_y))

    def scroll(self, delta: float):
        self.scroll_y = max(0, min(self.scroll_y - delta,
                                   self.content_height - self._size.height))

    @property
    def scroll_percent(self) -> float:
        if self.content_height <= self._size.height:
            return 0
        return self.scroll_y / (self.content_height - self._size.height)


class Padding(Widget):
    """Добавляет отступы вокруг child."""
    def __init__(self, child: Widget = None, all: float = 8, **kw):
        super().__init__(padding=all, **kw)
        if child:
            self.add_child(child)


class Center(Widget):
    """Центрирует child."""
    def layout(self, offset: Offset):
        self._offset = offset
        if self._children:
            child = self._children[0]
            cx = offset.x + (self._size.width - child._size.width) / 2
            cy = offset.y + (self._size.height - child._size.height) / 2
            child.layout(Offset(cx, cy))


class Expanded(Widget):
    """Занимает всё доступное пространство в Row/Column."""
    def __init__(self, child: Widget = None, flex: int = 1, **kw):
        super().__init__(**kw)
        self.flex = flex
        if child:
            self.add_child(child)

    def measure(self, constraints: Constraints) -> Size:
        self._size = Size(constraints.max_width, constraints.max_height)
        if self._children:
            self._children[0].measure(constraints)
        return self._size
