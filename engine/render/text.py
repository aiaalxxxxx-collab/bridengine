"""
BOSS 8: TEXT ENGINE — Шрифты и Текст.
FreeType + HarfBuzz: glyph cache, shaping, rich text, emoji.
Fallback на Pillow для прототипа.
"""
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto


class TextAlign(Enum):
    LEFT = auto()
    CENTER = auto()
    RIGHT = auto()


class FontWeight(Enum):
    NORMAL = 400
    BOLD = 700
    LIGHT = 300


class FontStyle(Enum):
    NORMAL = auto()
    ITALIC = auto()


@dataclass
class Font:
    """Описание шрифта."""
    family: str = "Inter"
    size: int = 14
    weight: FontWeight = FontWeight.NORMAL
    style: FontStyle = FontStyle.NORMAL

    @property
    def is_bold(self) -> bool:
        return self.weight == FontWeight.BOLD

    @property
    def is_italic(self) -> bool:
        return self.style == FontStyle.ITALIC

    def copy(self, **kwargs) -> "Font":
        d = {"family": self.family, "size": self.size, "weight": self.weight, "style": self.style}
        d.update(kwargs)
        return Font(**d)


@dataclass
class GlyphInfo:
    """Информация о глифе."""
    char: str
    x: float
    y: float
    width: float
    height: float
    advance: float
    texture_x: int = 0
    texture_y: int = 0


@dataclass
class TextSpan:
    """Фрагмент текста с форматированием."""
    text: str
    font: Font = field(default_factory=Font)
    color: Tuple[int, int, int, int] = (255, 255, 255, 255)
    underline: bool = False
    strikethrough: bool = False
    code: bool = False


@dataclass
class TextLayout:
    """Результат layout текста."""
    spans: List[TextSpan]
    lines: List[List[GlyphInfo]] = field(default_factory=list)
    total_width: float = 0
    total_height: float = 0
    line_heights: List[float] = field(default_factory=list)


class GlyphCache:
    """Кэш растеризованных глифов (texture atlas)."""
    def __init__(self, atlas_size: int = 1024):
        self._cache: Dict[str, GlyphInfo] = {}
        self._atlas_size = atlas_size
        self._cursor_x = 0
        self._cursor_y = 0
        self._row_height = 0

    def get(self, key: str) -> Optional[GlyphInfo]:
        return self._cache.get(key)

    def put(self, key: str, glyph: GlyphInfo):
        self._cache[key] = glyph

    @property
    def size(self) -> int:
        return len(self._cache)

    def clear(self):
        self._cache.clear()
        self._cursor_x = 0
        self._cursor_y = 0


class TextEngine:
    """
    Текстовый движок.
    FreeType для растеризации, HarfBuzz для shaping.
    Поддержка rich text: **bold**, *italic*, `code`, ~~strike~~.
    Поддержка emoji и кириллицы.
    """

    def __init__(self):
        self._glyph_cache = GlyphCache()
        self._fonts: Dict[str, Any] = {}
        self._backend = "none"
        self._default_font = Font()
        self._line_spacing = 1.3  # множитель

    def init(self) -> bool:
        """Инициализация текстового движка."""
        # Try FreeType
        try:
            import freetype
            self._backend = "freetype"
            print("[TextEngine] FreeType backend")
            return True
        except ImportError:
            pass

        # Try Pillow
        try:
            from PIL import ImageFont
            self._backend = "pillow"
            print("[TextEngine] Pillow fallback")
            return True
        except ImportError:
            pass

        self._backend = "basic"
        print("[TextEngine] Basic backend (no font rendering)")
        return True

    def load_font(self, path: str, name: str = None) -> bool:
        """Загрузить шрифт из TTF/OTF файла."""
        font_name = name or os.path.splitext(os.path.basename(path))[0]
        if self._backend == "freetype":
            try:
                import freetype
                face = freetype.Face(path)
                self._fonts[font_name] = face
                return True
            except Exception as e:
                print(f"[TextEngine] Failed to load {path}: {e}")
                return False
        elif self._backend == "pillow":
            try:
                from PIL import ImageFont
                self._fonts[font_name] = path  # Store path, load at size
                return True
            except Exception:
                return False
        return False

    def parse_rich_text(self, text: str, base_font: Font = None) -> List[TextSpan]:
        """
        Парсинг rich text: **bold** *italic* `code` ~~strike~~
        """
        font = base_font or self._default_font
        spans = []
        i = 0
        current_text = ""

        while i < len(text):
            # **bold**
            if text[i:i+2] == "**":
                if current_text:
                    spans.append(TextSpan(text=current_text, font=font))
                    current_text = ""
                end = text.find("**", i + 2)
                if end != -1:
                    bold_font = font.copy(weight=FontWeight.BOLD)
                    spans.append(TextSpan(text=text[i+2:end], font=bold_font))
                    i = end + 2
                    continue
            # *italic*
            elif text[i] == "*" and (i + 1 < len(text) and text[i+1] != "*"):
                if current_text:
                    spans.append(TextSpan(text=current_text, font=font))
                    current_text = ""
                end = text.find("*", i + 1)
                if end != -1:
                    italic_font = font.copy(style=FontStyle.ITALIC)
                    spans.append(TextSpan(text=text[i+1:end], font=italic_font))
                    i = end + 1
                    continue
            # `code`
            elif text[i] == "`":
                if current_text:
                    spans.append(TextSpan(text=current_text, font=font))
                    current_text = ""
                end = text.find("`", i + 1)
                if end != -1:
                    code_font = font.copy(family="monospace")
                    spans.append(TextSpan(text=text[i+1:end], font=code_font, code=True))
                    i = end + 1
                    continue
            # ~~strikethrough~~
            elif text[i:i+2] == "~~":
                if current_text:
                    spans.append(TextSpan(text=current_text, font=font))
                    current_text = ""
                end = text.find("~~", i + 2)
                if end != -1:
                    spans.append(TextSpan(text=text[i+2:end], font=font, strikethrough=True))
                    i = end + 2
                    continue

            current_text += text[i]
            i += 1

        if current_text:
            spans.append(TextSpan(text=current_text, font=font))

        return spans

    def measure_text(self, text: str, font: Font = None) -> Tuple[float, float]:
        """Измерить размер текста."""
        f = font or self._default_font
        # Rough estimation: char_width * len, line_height
        char_width = f.size * 0.6
        line_height = f.size * self._line_spacing
        lines = text.split("\n")
        max_width = max(len(line) * char_width for line in lines) if lines else 0
        total_height = len(lines) * line_height
        return (max_width, total_height)

    def layout_text(
        self,
        text: str,
        max_width: float = 0,
        font: Font = None,
        align: TextAlign = TextAlign.LEFT,
    ) -> TextLayout:
        """Word wrap + layout."""
        f = font or self._default_font
        spans = self.parse_rich_text(text, f)
        char_width = f.size * 0.6
        line_height = f.size * self._line_spacing

        layout = TextLayout(spans=spans)
        current_line: List[GlyphInfo] = []
        x, y = 0.0, 0.0

        for span in spans:
            for char in span.text:
                if char == "\n":
                    layout.lines.append(current_line)
                    layout.line_heights.append(line_height)
                    current_line = []
                    x = 0
                    y += line_height
                    continue

                glyph = GlyphInfo(
                    char=char, x=x, y=y,
                    width=char_width, height=f.size,
                    advance=char_width,
                )

                if max_width > 0 and x + char_width > max_width and char == " ":
                    layout.lines.append(current_line)
                    layout.line_heights.append(line_height)
                    current_line = []
                    x = 0
                    y += line_height
                    continue

                current_line.append(glyph)
                x += char_width

        if current_line:
            layout.lines.append(current_line)
            layout.line_heights.append(line_height)

        layout.total_width = max(
            (sum(g.advance for g in line) for line in layout.lines),
            default=0,
        )
        layout.total_height = y + line_height
        return layout

    @property
    def backend(self) -> str:
        return self._backend

    @property
    def cache_size(self) -> int:
        return self._glyph_cache.size
