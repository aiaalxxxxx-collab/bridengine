"""
ListView — виртуальный скролл 100K items (рендерит только видимые).
"""
from .base import Widget, Constraints, Size, Offset
from typing import Callable, List, Optional


class ListItem(Widget):
    """Один элемент списка."""
    def __init__(self, index: int = 0, data: dict = None, **kw):
        kw.setdefault("height", 64)
        super().__init__(**kw)
        self.index = index
        self.data = data or {}


class ListView(Widget):
    """
    Виртуальный список — рендерит только видимые элементы.
    Как RecyclerView (Android) / UITableView (iOS).
    Поддержка 100K+ items.
    """
    def __init__(
        self,
        item_count: int = 0,
        item_height: float = 64,
        item_builder: Callable = None,
        **kw,
    ):
        super().__init__(**kw)
        self.item_count = item_count
        self.item_height = item_height
        self.item_builder = item_builder  # (index) -> Widget
        self.scroll_y: float = 0
        self._visible_items: List[Widget] = []
        self._viewport_height: float = 0

    def measure(self, constraints: Constraints) -> Size:
        w = self.width or constraints.max_width
        h = self.height or constraints.max_height
        self._viewport_height = h
        self._size = Size(w, h)
        return self._size

    def layout(self, offset: Offset):
        self._offset = offset
        self._rebuild_visible()

    def _rebuild_visible(self):
        """Пересобрать список видимых элементов."""
        self._visible_items.clear()
        if self.item_count == 0 or not self.item_builder:
            return

        first = max(0, int(self.scroll_y / self.item_height))
        visible_count = int(self._viewport_height / self.item_height) + 2
        last = min(first + visible_count, self.item_count)

        for i in range(first, last):
            item = self.item_builder(i)
            if item:
                y = self._offset.y + (i * self.item_height) - self.scroll_y
                item.measure(Constraints(
                    max_width=self._size.width,
                    max_height=self.item_height,
                ))
                item.layout(Offset(self._offset.x, y))
                self._visible_items.append(item)

    def paint(self, renderer):
        if not self.visible:
            return
        from engine.render.renderer2d import Rect
        renderer.push_clip(Rect(
            self._offset.x, self._offset.y,
            self._size.width, self._size.height,
        ))
        for item in self._visible_items:
            item.paint(renderer)
        renderer.pop_clip()

    def scroll(self, delta: float):
        max_scroll = max(0, self.item_count * self.item_height - self._viewport_height)
        self.scroll_y = max(0, min(self.scroll_y - delta, max_scroll))
        self._rebuild_visible()

    def scroll_to_index(self, index: int):
        self.scroll_y = index * self.item_height
        self._rebuild_visible()

    @property
    def visible_count(self) -> int:
        return len(self._visible_items)

    @property
    def total_height(self) -> float:
        return self.item_count * self.item_height
