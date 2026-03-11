"""BOSS 33: WEB RENDERER — Paint commands, Display list, Render pipeline.

Full rendering pipeline:
  HTML → DOM (htmlparser) → Style Tree (cssparser) → Layout Tree (layout)
  → Display List (webrenderer) → Paint Commands → Screen

Features:
- PaintCommand: rect, text, border, image, gradient, shadow, clip
- DisplayList: ordered list of paint commands with z-index sorting
- RenderTree: builds display list from layout tree
- TextRenderer: measures and breaks text into lines
- LayerCompositor: composites layers with opacity and transforms
- WebRenderer: top-level orchestrator for full render pipeline
"""
import logging, math, colorsys
from typing import Optional, List, Dict, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
log = logging.getLogger("web.render")


# ═══════════════════════════════════════════════════════
# PAINT COMMANDS
# ═══════════════════════════════════════════════════════

class PaintType(Enum):
    """Types of paint operations."""
    RECT = "rect"
    TEXT = "text"
    BORDER = "border"
    IMAGE = "image"
    GRADIENT = "gradient"
    SHADOW = "shadow"
    CLIP = "clip"
    LINE = "line"
    CIRCLE = "circle"


@dataclass
class Color:
    """RGBA color."""
    r: int = 0
    g: int = 0
    b: int = 0
    a: float = 1.0

    @staticmethod
    def from_css(value):
        """Parse CSS color string."""
        if not value:
            return Color(0, 0, 0, 1.0)
        value = str(value).strip().lower()
        CSS_COLORS = {
            "black": (0,0,0), "white": (255,255,255), "red": (255,0,0),
            "green": (0,128,0), "blue": (0,0,255), "yellow": (255,255,0),
            "cyan": (0,255,255), "magenta": (255,0,255), "gray": (128,128,128),
            "grey": (128,128,128), "silver": (192,192,192), "maroon": (128,0,0),
            "olive": (128,128,0), "lime": (0,255,0), "aqua": (0,255,255),
            "teal": (0,128,128), "navy": (0,0,128), "fuchsia": (255,0,255),
            "purple": (128,0,128), "orange": (255,165,0), "pink": (255,192,203),
            "transparent": (0,0,0),
        }
        if value in CSS_COLORS:
            r, g, b = CSS_COLORS[value]
            a = 0.0 if value == "transparent" else 1.0
            return Color(r, g, b, a)
        if value.startswith("#"):
            h = value[1:]
            if len(h) == 3:
                h = h[0]*2 + h[1]*2 + h[2]*2
            if len(h) == 6:
                return Color(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))
            if len(h) == 8:
                return Color(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16), int(h[6:8],16)/255)
        if value.startswith("rgb"):
            inner = value.split("(")[1].rstrip(")")
            parts = [p.strip() for p in inner.split(",")]
            if len(parts) >= 3:
                r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
                a = float(parts[3]) if len(parts) > 3 else 1.0
                return Color(r, g, b, a)
        return Color(0, 0, 0, 1.0)

    def to_tuple(self):
        return (self.r, self.g, self.b, self.a)

    def to_hex(self):
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}"

    def blend(self, other, t=0.5):
        """Blend two colors."""
        return Color(
            int(self.r + (other.r - self.r) * t),
            int(self.g + (other.g - self.g) * t),
            int(self.b + (other.b - self.b) * t),
            self.a + (other.a - self.a) * t)

    def with_alpha(self, a):
        return Color(self.r, self.g, self.b, a)


@dataclass
class PaintCommand:
    """A single paint operation in the display list."""
    type: PaintType
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    color: Color = field(default_factory=Color)
    text: str = ""
    font_size: float = 16.0
    font_family: str = "sans-serif"
    font_weight: str = "normal"
    font_style: str = "normal"
    border_radius: float = 0.0
    border_width: float = 0.0
    border_color: Color = field(default_factory=Color)
    border_style: str = "solid"
    opacity: float = 1.0
    z_index: int = 0
    clip_rect: Optional[Tuple[float,float,float,float]] = None
    image_url: str = ""
    gradient_stops: List[Tuple[float, Color]] = field(default_factory=list)
    gradient_direction: str = "to bottom"
    shadow_offset_x: float = 0.0
    shadow_offset_y: float = 0.0
    shadow_blur: float = 0.0
    shadow_color: Color = field(default_factory=Color)
    node: Any = None

    def intersects(self, vx, vy, vw, vh):
        """Check if this command is visible in viewport."""
        return not (self.x + self.width < vx or self.x > vx + vw or
                    self.y + self.height < vy or self.y > vy + vh)

    def contains_point(self, px, py):
        return (self.x <= px <= self.x + self.width and
                self.y <= py <= self.y + self.height)


# ═══════════════════════════════════════════════════════
# TEXT RENDERER
# ═══════════════════════════════════════════════════════

class TextRenderer:
    """Text measurement and line breaking."""
    CHAR_WIDTHS = {
        "serif": 0.52, "sans-serif": 0.50, "monospace": 0.60,
        "arial": 0.50, "helvetica": 0.50, "times": 0.48,
        "courier": 0.60, "verdana": 0.55, "georgia": 0.52,
    }

    @classmethod
    def measure_text(cls, text, font_size=16, font_family="sans-serif"):
        """Measure text width in pixels."""
        ratio = cls.CHAR_WIDTHS.get(font_family.lower().strip(), 0.50)
        return len(text) * font_size * ratio

    @classmethod
    def measure_height(cls, font_size=16, line_height=1.2):
        return font_size * line_height

    @classmethod
    def break_lines(cls, text, max_width, font_size=16, font_family="sans-serif"):
        """Break text into lines that fit within max_width."""
        words = text.split()
        if not words: return []
        lines = []
        current_line = ""
        for word in words:
            test = (current_line + " " + word).strip()
            if cls.measure_text(test, font_size, font_family) <= max_width:
                current_line = test
            else:
                if current_line: lines.append(current_line)
                current_line = word
        if current_line: lines.append(current_line)
        return lines


# ═══════════════════════════════════════════════════════
# DISPLAY LIST
# ═══════════════════════════════════════════════════════

class DisplayList:
    """Ordered list of paint commands for rendering."""
    def __init__(self):
        self.commands: List[PaintCommand] = []
        self._sorted = False

    def add(self, cmd):
        self.commands.append(cmd)
        self._sorted = False

    def sort_by_z_index(self):
        if not self._sorted:
            self.commands.sort(key=lambda c: c.z_index)
            self._sorted = True

    def get_visible(self, viewport_x=0, viewport_y=0, viewport_w=1280, viewport_h=720):
        """Get commands visible in viewport (frustum culling)."""
        self.sort_by_z_index()
        return [c for c in self.commands
                if c.intersects(viewport_x, viewport_y, viewport_w, viewport_h)]

    def hit_test(self, x, y):
        """Find topmost command at point."""
        self.sort_by_z_index()
        for cmd in reversed(self.commands):
            if cmd.contains_point(x, y): return cmd
        return None

    def clear(self):
        self.commands.clear(); self._sorted = False

    @property
    def count(self): return len(self.commands)

    @property
    def stats(self):
        types = {}
        for c in self.commands:
            types[c.type.value] = types.get(c.type.value, 0) + 1
        return {"total": len(self.commands), "by_type": types}


# ═══════════════════════════════════════════════════════
# RENDER TREE BUILDER
# ═══════════════════════════════════════════════════════

def _px(value, default=0.0):
    """Parse CSS px value."""
    if not value: return default
    s = str(value).strip().lower()
    if s.endswith("px"):
        try: return float(s[:-2])
        except: return default
    if s.endswith("em"):
        try: return float(s[:-2]) * 16
        except: return default
    try: return float(s)
    except: return default


class RenderTreeBuilder:
    """Builds display list from layout tree."""

    def build(self, layout_root, display_list=None):
        """Walk layout tree, emit paint commands."""
        dl = display_list or DisplayList()
        if layout_root is None: return dl
        self._paint_box(layout_root, dl)
        return dl

    def _paint_box(self, box, dl):
        style = box.style or {}
        z = int(_px(style.get("z-index", "0")))
        opacity = float(style.get("opacity", "1"))
        rect = box.box.border_box

        # 1. Box shadow
        shadow = style.get("box-shadow")
        if shadow and shadow != "none":
            dl.add(PaintCommand(
                type=PaintType.SHADOW, x=rect.x, y=rect.y,
                width=rect.width, height=rect.height,
                shadow_blur=4, shadow_color=Color(0,0,0,0.3),
                z_index=z - 1, opacity=opacity, node=box.node))

        # 2. Background
        bg = style.get("background-color", style.get("background"))
        if bg and bg != "transparent":
            br = _px(style.get("border-radius", "0"))
            dl.add(PaintCommand(
                type=PaintType.RECT, x=rect.x, y=rect.y,
                width=rect.width, height=rect.height,
                color=Color.from_css(bg), border_radius=br,
                z_index=z, opacity=opacity, node=box.node))

        # 3. Background gradient
        bg_img = style.get("background-image", "")
        if bg_img and "gradient" in bg_img:
            dl.add(PaintCommand(
                type=PaintType.GRADIENT, x=rect.x, y=rect.y,
                width=rect.width, height=rect.height,
                z_index=z, opacity=opacity, node=box.node))

        # 4. Border
        bw = _px(style.get("border-width", style.get("border-top-width", "0")))
        if bw > 0:
            bc = Color.from_css(style.get("border-color", "black"))
            bs = style.get("border-style", "solid")
            br = _px(style.get("border-radius", "0"))
            dl.add(PaintCommand(
                type=PaintType.BORDER, x=rect.x, y=rect.y,
                width=rect.width, height=rect.height,
                border_width=bw, border_color=bc, border_style=bs,
                border_radius=br, z_index=z, opacity=opacity, node=box.node))

        # 5. Text content
        if box.text:
            text = box.text.strip()
            if text:
                fs = _px(style.get("font-size", "16"), 16)
                ff = style.get("font-family", "sans-serif")
                fw = style.get("font-weight", "normal")
                fi = style.get("font-style", "normal")
                tc = Color.from_css(style.get("color", "black"))
                content = box.box.content
                lines = TextRenderer.break_lines(text, content.width, fs, ff)
                lh = TextRenderer.measure_height(fs)
                for i, line in enumerate(lines):
                    ly = content.y + i * lh
                    lw = TextRenderer.measure_text(line, fs, ff)
                    ta = style.get("text-align", "left")
                    lx = content.x
                    if ta == "center": lx = content.x + (content.width - lw) / 2
                    elif ta == "right": lx = content.x + content.width - lw
                    dl.add(PaintCommand(
                        type=PaintType.TEXT, x=lx, y=ly,
                        width=lw, height=lh, text=line,
                        color=tc, font_size=fs, font_family=ff,
                        font_weight=fw, font_style=fi,
                        z_index=z + 1, opacity=opacity, node=box.node))

        # 6. Background image
        bg_img_url = style.get("background-image", "")
        if bg_img_url and bg_img_url.startswith("url("):
            url = bg_img_url[4:].rstrip(")")
            dl.add(PaintCommand(
                type=PaintType.IMAGE, x=rect.x, y=rect.y,
                width=rect.width, height=rect.height,
                image_url=url, z_index=z, opacity=opacity, node=box.node))

        # 7. <img> tag
        if box.node and hasattr(box.node, "tag") and box.node.tag == "img":
            src = box.node.get_attribute("src") or ""
            if src:
                dl.add(PaintCommand(
                    type=PaintType.IMAGE, x=rect.x, y=rect.y,
                    width=rect.width, height=rect.height,
                    image_url=src, z_index=z, opacity=opacity, node=box.node))

        # 8. List markers
        if box.node and hasattr(box.node, "tag") and box.node.tag == "li":
            marker_x = box.box.content.x - 16
            marker_y = box.box.content.y + 4
            dl.add(PaintCommand(
                type=PaintType.CIRCLE, x=marker_x, y=marker_y,
                width=6, height=6, color=Color.from_css("black"),
                z_index=z + 1, opacity=opacity, node=box.node))

        # Recurse children
        for child in box.children:
            self._paint_box(child, dl)


# ═══════════════════════════════════════════════════════
# LAYER COMPOSITOR
# ═══════════════════════════════════════════════════════

class Layer:
    """A compositing layer with its own display list."""
    def __init__(self, z_index=0, opacity=1.0):
        self.z_index = z_index
        self.opacity = opacity
        self.commands: List[PaintCommand] = []
        self.transform = None
        self.clip_rect = None


class LayerCompositor:
    """Composites layers in z-order with opacity blending."""

    def composite(self, display_list):
        """Split display list into layers and composite."""
        layers = self._build_layers(display_list)
        layers.sort(key=lambda l: l.z_index)
        result = DisplayList()
        for layer in layers:
            for cmd in layer.commands:
                cmd.opacity *= layer.opacity
                result.add(cmd)
        return result

    def _build_layers(self, display_list):
        layer_map = {}
        for cmd in display_list.commands:
            z = cmd.z_index
            if z not in layer_map:
                layer_map[z] = Layer(z_index=z, opacity=1.0)
            layer_map[z].commands.append(cmd)
        return list(layer_map.values())


# ═══════════════════════════════════════════════════════
# FRAME BUFFER (virtual pixel buffer)
# ═══════════════════════════════════════════════════════

class FrameBuffer:
    """Virtual frame buffer for pixel-level rendering."""
    def __init__(self, width=1280, height=720):
        self.width = width
        self.height = height
        self.pixels = [(255,255,255,255)] * (width * height)
        self.depth = [0] * (width * height)

    def set_pixel(self, x, y, color, z=0):
        x, y = int(x), int(y)
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = y * self.width + x
            if z >= self.depth[idx]:
                self.depth[idx] = z
                if color.a >= 1.0:
                    self.pixels[idx] = (color.r, color.g, color.b, 255)
                else:
                    # Alpha blending
                    bg = self.pixels[idx]
                    a = color.a
                    r = int(color.r * a + bg[0] * (1-a))
                    g = int(color.g * a + bg[1] * (1-a))
                    b = int(color.b * a + bg[2] * (1-a))
                    self.pixels[idx] = (r, g, b, 255)

    def fill_rect(self, x, y, w, h, color, z=0):
        for py in range(max(0,int(y)), min(self.height, int(y+h))):
            for px in range(max(0,int(x)), min(self.width, int(x+w))):
                self.set_pixel(px, py, color, z)

    def clear(self, color=None):
        c = color or Color(255, 255, 255, 1.0)
        self.pixels = [(c.r, c.g, c.b, 255)] * (self.width * self.height)
        self.depth = [0] * (self.width * self.height)

    @property
    def stats(self):
        non_white = sum(1 for p in self.pixels if p != (255,255,255,255))
        return {"size": f"{self.width}x{self.height}",
                "total_pixels": self.width * self.height,
                "painted_pixels": non_white}


# ═══════════════════════════════════════════════════════
# WEB RENDERER — Top-level orchestrator
# ═══════════════════════════════════════════════════════

class WebRenderer:
    """Top-level renderer: DOM → Style → Layout → Paint → Display."""

    def __init__(self, viewport_width=1280, viewport_height=720):
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.render_builder = RenderTreeBuilder()
        self.compositor = LayerCompositor()
        self.display_list = DisplayList()
        self.frame_buffer = None
        self.scroll_x = 0
        self.scroll_y = 0
        self._frame_count = 0

    def render(self, html_source, css_source=""):
        """Full render pipeline: HTML string → display list."""
        from .htmlparser import HTMLParser
        from .cssparser import CSSParser, StyleResolver
        from .layout import LayoutEngine

        # Step 1: Parse HTML → DOM
        parser = HTMLParser()
        document = parser.parse(html_source)

        # Step 2: Parse CSS → Stylesheet
        css_parser = CSSParser()
        all_css = css_source
        for style_text in document.styles:
            all_css += style_text
        stylesheet = css_parser.parse(all_css) if all_css else []

        # Step 3: Build style tree
        resolver = StyleResolver(stylesheet)
        body = document.body or document.html
        if not body: return self.display_list
        style_tree = resolver.resolve(body)

        # Step 4: Build layout tree
        layout_engine = LayoutEngine(self.viewport_width, self.viewport_height)
        layout_root = layout_engine.build_layout_tree(style_tree)
        if layout_root:
            layout_engine.layout(layout_root)

        # Step 5: Build display list
        self.display_list = self.render_builder.build(layout_root)

        # Step 6: Composite layers
        self.display_list = self.compositor.composite(self.display_list)
        self._frame_count += 1

        return self.display_list

    def render_from_layout(self, layout_root):
        """Render from existing layout tree (skip parse/style steps)."""
        self.display_list = self.render_builder.build(layout_root)
        self.display_list = self.compositor.composite(self.display_list)
        self._frame_count += 1
        return self.display_list

    def render_to_buffer(self, html_source, css_source=""):
        """Render to pixel buffer (software rasterization)."""
        dl = self.render(html_source, css_source)
        self.frame_buffer = FrameBuffer(self.viewport_width, self.viewport_height)
        self._rasterize(dl, self.frame_buffer)
        return self.frame_buffer

    def _rasterize(self, dl, fb):
        """Convert display list to pixels."""
        for cmd in dl.get_visible(self.scroll_x, self.scroll_y,
                                  self.viewport_width, self.viewport_height):
            if cmd.type == PaintType.RECT:
                c = cmd.color.with_alpha(cmd.color.a * cmd.opacity)
                fb.fill_rect(cmd.x - self.scroll_x, cmd.y - self.scroll_y,
                             cmd.width, cmd.height, c, cmd.z_index)
            elif cmd.type == PaintType.BORDER:
                c = cmd.border_color.with_alpha(cmd.border_color.a * cmd.opacity)
                bw = cmd.border_width
                x, y = cmd.x - self.scroll_x, cmd.y - self.scroll_y
                fb.fill_rect(x, y, cmd.width, bw, c, cmd.z_index)  # top
                fb.fill_rect(x, y + cmd.height - bw, cmd.width, bw, c, cmd.z_index)  # bottom
                fb.fill_rect(x, y, bw, cmd.height, c, cmd.z_index)  # left
                fb.fill_rect(x + cmd.width - bw, y, bw, cmd.height, c, cmd.z_index)  # right

    def get_visible_commands(self):
        """Get commands visible in current viewport."""
        return self.display_list.get_visible(
            self.scroll_x, self.scroll_y,
            self.viewport_width, self.viewport_height)

    def scroll_to(self, x, y):
        self.scroll_x = max(0, x)
        self.scroll_y = max(0, y)

    def scroll_by(self, dx, dy):
        self.scroll_to(self.scroll_x + dx, self.scroll_y + dy)

    def hit_test(self, x, y):
        """Find element at screen coordinates."""
        world_x = x + self.scroll_x
        world_y = y + self.scroll_y
        return self.display_list.hit_test(world_x, world_y)

    def resize(self, width, height):
        self.viewport_width = width
        self.viewport_height = height

    @property
    def stats(self):
        dl_stats = self.display_list.stats if self.display_list else {}
        fb_stats = self.frame_buffer.stats if self.frame_buffer else {}
        return {
            "viewport": f"{self.viewport_width}x{self.viewport_height}",
            "scroll": f"({self.scroll_x}, {self.scroll_y})",
            "frame_count": self._frame_count,
            "display_list": dl_stats,
            "frame_buffer": fb_stats,
        }
