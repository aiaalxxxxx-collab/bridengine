"""BOSS 31: LAYOUT ENGINE — Box Model + Block + Inline + Flex + Grid + Float + Position."""
import logging, math
from typing import Optional, List, Dict, Tuple
from enum import Enum
from dataclasses import dataclass, field
log = logging.getLogger("web.layout")


@dataclass
class Rect:
    """Rectangle: x, y, width, height."""
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def right(self): return self.x + self.width
    @property
    def bottom(self): return self.y + self.height

    def contains(self, px, py):
        return self.x <= px <= self.right and self.y <= py <= self.bottom


@dataclass
class EdgeSizes:
    """Margin, border, or padding on 4 sides."""
    top: float = 0.0
    right: float = 0.0
    bottom: float = 0.0
    left: float = 0.0

    @property
    def horizontal(self): return self.left + self.right
    @property
    def vertical(self): return self.top + self.bottom


@dataclass
class BoxModel:
    """CSS box model: content + padding + border + margin."""
    content: Rect = field(default_factory=Rect)
    padding: EdgeSizes = field(default_factory=EdgeSizes)
    border: EdgeSizes = field(default_factory=EdgeSizes)
    margin: EdgeSizes = field(default_factory=EdgeSizes)

    @property
    def padding_box(self):
        return Rect(
            self.content.x - self.padding.left,
            self.content.y - self.padding.top,
            self.content.width + self.padding.horizontal,
            self.content.height + self.padding.vertical)

    @property
    def border_box(self):
        pb = self.padding_box
        return Rect(
            pb.x - self.border.left,
            pb.y - self.border.top,
            pb.width + self.border.horizontal,
            pb.height + self.border.vertical)

    @property
    def margin_box(self):
        bb = self.border_box
        return Rect(
            bb.x - self.margin.left,
            bb.y - self.margin.top,
            bb.width + self.margin.horizontal,
            bb.height + self.margin.vertical)

    @property
    def total_width(self):
        return (self.content.width + self.padding.horizontal +
                self.border.horizontal + self.margin.horizontal)

    @property
    def total_height(self):
        return (self.content.height + self.padding.vertical +
                self.border.vertical + self.margin.vertical)


class DisplayType(Enum):
    BLOCK = "block"
    INLINE = "inline"
    INLINE_BLOCK = "inline-block"
    FLEX = "flex"
    GRID = "grid"
    TABLE = "table"
    TABLE_ROW = "table-row"
    TABLE_CELL = "table-cell"
    LIST_ITEM = "list-item"
    NONE = "none"


class PositionType(Enum):
    STATIC = "static"
    RELATIVE = "relative"
    ABSOLUTE = "absolute"
    FIXED = "fixed"
    STICKY = "sticky"


class LayoutBox:
    """A box in the layout tree — wraps a DOM node + computed style."""
    def __init__(self, node=None, style=None, display=DisplayType.BLOCK):
        self.node = node
        self.style = style or {}
        self.display = display
        self.position = PositionType.STATIC
        self.box = BoxModel()
        self.children: List["LayoutBox"] = []
        self.text: str = ""
        self.is_anonymous = False
        self._dirty = True

    def add_child(self, child):
        self.children.append(child)
        return child

    @property
    def is_block(self):
        return self.display in (DisplayType.BLOCK, DisplayType.FLEX,
                                DisplayType.GRID, DisplayType.LIST_ITEM,
                                DisplayType.TABLE)

    @property
    def is_inline(self):
        return self.display in (DisplayType.INLINE, DisplayType.INLINE_BLOCK)

    @property
    def content_rect(self):
        return self.box.content

    @property
    def border_rect(self):
        return self.box.border_box

    def __repr__(self):
        tag = self.node.tag if self.node else "anon"
        return f"LayoutBox({tag} {self.display.value} {self.box.content.width:.0f}x{self.box.content.height:.0f})"


def _parse_px(value, default=0.0):
    """Parse CSS length value to pixels."""
    if not value:
        return default
    value = str(value).strip().lower()
    if value == "auto" or value == "none":
        return default
    if value.endswith("px"):
        try: return float(value[:-2])
        except: return default
    if value.endswith("em"):
        try: return float(value[:-2]) * 16
        except: return default
    if value.endswith("rem"):
        try: return float(value[:-3]) * 16
        except: return default
    if value.endswith("%"):
        return default
    try: return float(value)
    except: return default


class LayoutEngine:
    """Layout engine — builds layout tree from DOM + CSSOM, computes geometry."""
    DEFAULT_FONT_SIZE = 16
    DEFAULT_LINE_HEIGHT = 1.2
    CHAR_WIDTH = 8

    def __init__(self, viewport_width=1280, viewport_height=720):
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height

    def build_layout_tree(self, style_tree) -> Optional[LayoutBox]:
        if not style_tree:
            return None
        node = style_tree.get("node")
        style = style_tree.get("style", {})
        children = style_tree.get("children", [])
        display_str = style.get("display", "block")
        if display_str == "none":
            return None
        display = DisplayType.BLOCK
        for dt in DisplayType:
            if dt.value == display_str:
                display = dt
                break
        from .htmlparser import NodeType
        if node and node.node_type == NodeType.TEXT:
            box = LayoutBox(node=node, style=style, display=DisplayType.INLINE)
            box.text = node.text
            return box
        box = LayoutBox(node=node, style=style, display=display)
        pos_str = style.get("position", "static")
        for pt in PositionType:
            if pt.value == pos_str:
                box.position = pt
                break
        for child_tree in children:
            child_box = self.build_layout_tree(child_tree)
            if child_box:
                box.add_child(child_box)
        return box

    def layout(self, root: LayoutBox, containing_width=0):
        w = containing_width or self.viewport_width
        self._layout_box(root, w)
        return root

    def _layout_box(self, box, containing_width):
        self._resolve_box_model(box, containing_width)
        if box.display == DisplayType.FLEX:
            self._layout_flex(box)
        elif box.display == DisplayType.GRID:
            self._layout_grid(box)
        elif box.is_block:
            self._layout_block(box)
        elif box.is_inline:
            self._layout_inline(box, containing_width)

    def _resolve_box_model(self, box, containing_width):
        s = box.style
        box.box.margin = EdgeSizes(
            _parse_px(s.get("margin-top", s.get("margin", "0"))),
            _parse_px(s.get("margin-right", s.get("margin", "0"))),
            _parse_px(s.get("margin-bottom", s.get("margin", "0"))),
            _parse_px(s.get("margin-left", s.get("margin", "0"))))
        box.box.padding = EdgeSizes(
            _parse_px(s.get("padding-top", s.get("padding", "0"))),
            _parse_px(s.get("padding-right", s.get("padding", "0"))),
            _parse_px(s.get("padding-bottom", s.get("padding", "0"))),
            _parse_px(s.get("padding-left", s.get("padding", "0"))))
        box.box.border = EdgeSizes(
            _parse_px(s.get("border-top-width", s.get("border-width", "0"))),
            _parse_px(s.get("border-right-width", s.get("border-width", "0"))),
            _parse_px(s.get("border-bottom-width", s.get("border-width", "0"))),
            _parse_px(s.get("border-left-width", s.get("border-width", "0"))))
        w = _parse_px(s.get("width"), default=-1)
        if w >= 0:
            box.box.content.width = w
        else:
            box.box.content.width = max(0, containing_width -
                box.box.margin.horizontal - box.box.padding.horizontal -
                box.box.border.horizontal)
        h = _parse_px(s.get("height"), default=-1)
        if h >= 0:
            box.box.content.height = h

    def _layout_block(self, box):
        y = box.box.content.y + box.box.padding.top + box.box.border.top
        x = box.box.content.x + box.box.padding.left + box.box.border.left
        cw = box.box.content.width
        for child in box.children:
            child.box.content.x = x + child.box.margin.left
            child.box.content.y = y + child.box.margin.top
            self._layout_box(child, cw)
            y += child.box.total_height
        if _parse_px(box.style.get("height"), -1) < 0:
            box.box.content.height = max(box.box.content.height,
                y - box.box.content.y - box.box.padding.top - box.box.border.top)

    def _layout_inline(self, box, containing_width):
        if box.text:
            text = box.text.strip()
            if text:
                fs = _parse_px(box.style.get("font-size", "16px"), 16)
                box.box.content.width = len(text) * self.CHAR_WIDTH * (fs / 16)
                box.box.content.height = fs * self.DEFAULT_LINE_HEIGHT

    def _layout_flex(self, box):
        direction = box.style.get("flex-direction", "row")
        justify = box.style.get("justify-content", "flex-start")
        align = box.style.get("align-items", "stretch")
        cw = box.box.content.width
        ch = box.box.content.height or self.viewport_height
        for child in box.children:
            self._resolve_box_model(child, cw)
        if direction == "row":
            total_w = sum(c.box.total_width for c in box.children)
            gap = 0.0
            if justify == "space-between" and len(box.children) > 1:
                gap = (cw - total_w) / (len(box.children) - 1)
            elif justify == "space-around" and box.children:
                gap = (cw - total_w) / len(box.children)
            elif justify == "center":
                gap = 0
            x = box.box.content.x
            if justify == "center":
                x += (cw - total_w) / 2
            elif justify == "space-around":
                x += gap / 2
            for child in box.children:
                child.box.content.x = x + child.box.margin.left
                child.box.content.y = box.box.content.y + child.box.margin.top
                if align == "stretch" and _parse_px(child.style.get("height"), -1) < 0:
                    child.box.content.height = ch - child.box.margin.vertical
                self._layout_box(child, child.box.content.width)
                x += child.box.total_width + gap
        else:
            total_h = sum(c.box.total_height for c in box.children)
            y = box.box.content.y
            for child in box.children:
                child.box.content.x = box.box.content.x + child.box.margin.left
                child.box.content.y = y + child.box.margin.top
                if align == "stretch" and _parse_px(child.style.get("width"), -1) < 0:
                    child.box.content.width = cw - child.box.margin.horizontal
                self._layout_box(child, cw)
                y += child.box.total_height
        if _parse_px(box.style.get("height"), -1) < 0:
            if direction == "row":
                max_h = max((c.box.total_height for c in box.children), default=0)
                box.box.content.height = max_h
            else:
                box.box.content.height = sum(c.box.total_height for c in box.children)

    def _layout_grid(self, box):
        cols_str = box.style.get("grid-template-columns", "1fr")
        cols = cols_str.split()
        num_cols = len(cols)
        if num_cols == 0:
            num_cols = 1
        cw = box.box.content.width
        gap = _parse_px(box.style.get("gap", box.style.get("grid-gap", "0")))
        col_width = (cw - gap * (num_cols - 1)) / num_cols
        row_height = _parse_px(box.style.get("grid-auto-rows", "auto"), 50)
        x0 = box.box.content.x
        y0 = box.box.content.y
        for i, child in enumerate(box.children):
            col = i % num_cols
            row = i // num_cols
            child.box.content.x = x0 + col * (col_width + gap)
            child.box.content.y = y0 + row * (row_height + gap)
            child.box.content.width = col_width
            if _parse_px(child.style.get("height"), -1) < 0:
                child.box.content.height = row_height
            self._layout_box(child, col_width)
        if box.children:
            last = box.children[-1]
            total_rows = (len(box.children) + num_cols - 1) // num_cols
            box.box.content.height = total_rows * (row_height + gap) - gap


class LayoutTree:
    """Convenience wrapper for full layout pipeline."""
    def __init__(self, viewport_width=1280, viewport_height=720):
        self.engine = LayoutEngine(viewport_width, viewport_height)
        self.root = None

    def build(self, style_tree) -> Optional[LayoutBox]:
        self.root = self.engine.build_layout_tree(style_tree)
        if self.root:
            self.engine.layout(self.root)
        return self.root

    def hit_test(self, x, y) -> Optional[LayoutBox]:
        if not self.root:
            return None
        return self._hit(self.root, x, y)

    def _hit(self, box, x, y):
        for child in reversed(box.children):
            r = self._hit(child, x, y)
            if r:
                return r
        if box.box.border_box.contains(x, y):
            return box
        return None

    def collect_boxes(self, box=None) -> List[LayoutBox]:
        if box is None:
            box = self.root
        if box is None:
            return []
        result = [box]
        for c in box.children:
            result.extend(self.collect_boxes(c))
        return result

    @property
    def stats(self):
        boxes = self.collect_boxes()
        return {
            "total_boxes": len(boxes),
            "block": sum(1 for b in boxes if b.is_block),
            "inline": sum(1 for b in boxes if b.is_inline),
            "viewport": f"{self.engine.viewport_width}x{self.engine.viewport_height}",
        }
