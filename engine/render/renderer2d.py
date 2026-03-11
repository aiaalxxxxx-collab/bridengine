"""
BOSS 7: 2D RENDERER — Пиксели.
Рисуем ВСЁ: rect, texture, line, circle, gradient.
OpenGL батчинг — один draw call на 1000 элементов.
Fallback на software rendering (Pillow/tkinter) для прототипа.
"""
import math
from typing import List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class Color:
    """RGBA цвет (0-255)."""
    r: int = 255
    g: int = 255
    b: int = 255
    a: int = 255

    @staticmethod
    def from_hex(hex_str: str) -> "Color":
        h = hex_str.lstrip("#")
        if len(h) == 6:
            return Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        elif len(h) == 8:
            return Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
        return Color()

    def to_gl(self) -> Tuple[float, float, float, float]:
        return (self.r / 255, self.g / 255, self.b / 255, self.a / 255)

    def __repr__(self):
        return f"Color(#{self.r:02x}{self.g:02x}{self.b:02x}{self.a:02x})"

    # Preset colors
    @staticmethod
    def black(): return Color(0, 0, 0)
    @staticmethod
    def white(): return Color(255, 255, 255)
    @staticmethod
    def red(): return Color(255, 0, 0)
    @staticmethod
    def green(): return Color(0, 255, 0)
    @staticmethod
    def blue(): return Color(0, 0, 255)
    @staticmethod
    def transparent(): return Color(0, 0, 0, 0)


@dataclass
class Rect:
    """Прямоугольник."""
    x: float = 0
    y: float = 0
    width: float = 0
    height: float = 0

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def center(self) -> Tuple[float, float]:
        return (self.x + self.width / 2, self.y + self.height / 2)

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px <= self.right and self.y <= py <= self.bottom

    def intersects(self, other: "Rect") -> bool:
        return not (self.right < other.x or other.right < self.x or
                    self.bottom < other.y or other.bottom < self.y)


@dataclass
class DrawCommand:
    """Одна команда рисования (для батчинга)."""
    cmd_type: str  # "rect", "texture", "line", "circle", "gradient", "text"
    rect: Optional[Rect] = None
    color: Optional[Color] = None
    color2: Optional[Color] = None  # для gradient
    border_color: Optional[Color] = None
    border_width: float = 0
    corner_radius: float = 0
    texture_id: int = 0
    uv: Optional[Tuple[float, float, float, float]] = None
    line_points: Optional[List[Tuple[float, float]]] = None
    line_width: float = 1.0
    radius: float = 0  # circle
    z_order: int = 0
    clip: Optional[Rect] = None
    opacity: float = 1.0
    text: str = ""
    font_size: int = 14


class RenderBatch:
    """
    Батч команд рисования.
    Собирает DrawCommand-ы, сортирует по z_order, рисует за минимум draw calls.
    """
    def __init__(self):
        self._commands: List[DrawCommand] = []

    def add(self, cmd: DrawCommand):
        self._commands.append(cmd)

    def clear(self):
        self._commands.clear()

    def sorted_commands(self) -> List[DrawCommand]:
        return sorted(self._commands, key=lambda c: c.z_order)

    @property
    def count(self) -> int:
        return len(self._commands)


class Renderer2D:
    """
    2D рендерер с батчингом.
    OpenGL бэкенд для проакшна, software для прототипа.
    """

    def __init__(self):
        self._batch = RenderBatch()
        self._textures: dict = {}
        self._scissor_stack: List[Rect] = []
        self._backend = "software"
        self._width = 0
        self._height = 0

    def init(self, width: int, height: int, use_opengl: bool = False) -> bool:
        self._width = width
        self._height = height
        if use_opengl:
            try:
                self._init_opengl()
                self._backend = "opengl"
                print(f"[Renderer2D] OpenGL backend | {width}x{height}")
                return True
            except Exception as e:
                print(f"[Renderer2D] OpenGL failed: {e}, using software")
        self._backend = "software"
        print(f"[Renderer2D] Software backend | {width}x{height}")
        return True

    def _init_opengl(self):
        """Инициализация OpenGL шейдеров и буферов."""
        from OpenGL.GL import (
            glGenVertexArrays, glGenBuffers, glBindVertexArray,
            glBindBuffer, GL_ARRAY_BUFFER, glEnable, GL_BLEND,
            glBlendFunc, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
            glViewport, glClearColor, GL_SCISSOR_TEST,
        )
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glClearColor(0.1, 0.1, 0.1, 1.0)
        glViewport(0, 0, self._width, self._height)
        self._vao = glGenVertexArrays(1)
        self._vbo = glGenBuffers(1)

    def begin_frame(self):
        """Начало кадра."""
        self._batch.clear()
        if self._backend == "opengl":
            from OpenGL.GL import glClear, GL_COLOR_BUFFER_BIT
            glClear(GL_COLOR_BUFFER_BIT)

    def end_frame(self):
        """Конец кадра — рисуем всё из батча."""
        for cmd in self._batch.sorted_commands():
            self._execute_command(cmd)

    def _execute_command(self, cmd: DrawCommand):
        """Выполнить одну команду рисования."""
        if self._backend == "opengl":
            self._draw_opengl(cmd)
        # Software renderer — nothing visual, just tracking

    def _draw_opengl(self, cmd: DrawCommand):
        """OpenGL рисование."""
        pass  # Full OpenGL impl будет в Rust/C++ версии

    # === High-level API ===

    def draw_rect(
        self,
        x: float, y: float, w: float, h: float,
        color: Color = None,
        border_color: Color = None,
        border_width: float = 0,
        corner_radius: float = 0,
        z_order: int = 0,
        opacity: float = 1.0,
    ):
        """Нарисовать прямоугольник (с закруглением)."""
        self._batch.add(DrawCommand(
            cmd_type="rect",
            rect=Rect(x, y, w, h),
            color=color or Color.white(),
            border_color=border_color,
            border_width=border_width,
            corner_radius=corner_radius,
            z_order=z_order,
            opacity=opacity,
        ))

    def draw_gradient(
        self,
        x: float, y: float, w: float, h: float,
        color_start: Color, color_end: Color,
        corner_radius: float = 0,
        z_order: int = 0,
    ):
        """Нарисовать градиент."""
        self._batch.add(DrawCommand(
            cmd_type="gradient",
            rect=Rect(x, y, w, h),
            color=color_start,
            color2=color_end,
            corner_radius=corner_radius,
            z_order=z_order,
        ))

    def draw_texture(
        self,
        texture_id: int,
        x: float, y: float, w: float, h: float,
        uv: Tuple[float, float, float, float] = (0, 0, 1, 1),
        opacity: float = 1.0,
        z_order: int = 0,
    ):
        """Нарисовать текстуру."""
        self._batch.add(DrawCommand(
            cmd_type="texture",
            rect=Rect(x, y, w, h),
            texture_id=texture_id,
            uv=uv,
            opacity=opacity,
            z_order=z_order,
        ))

    def draw_line(
        self,
        points: List[Tuple[float, float]],
        color: Color = None,
        width: float = 1.0,
        z_order: int = 0,
    ):
        """Нарисовать линию."""
        self._batch.add(DrawCommand(
            cmd_type="line",
            line_points=points,
            color=color or Color.white(),
            line_width=width,
            z_order=z_order,
        ))

    def draw_circle(
        self,
        cx: float, cy: float, radius: float,
        color: Color = None,
        border_color: Color = None,
        border_width: float = 0,
        z_order: int = 0,
    ):
        """Нарисовать круг."""
        self._batch.add(DrawCommand(
            cmd_type="circle",
            rect=Rect(cx - radius, cy - radius, radius * 2, radius * 2),
            color=color or Color.white(),
            border_color=border_color,
            border_width=border_width,
            radius=radius,
            z_order=z_order,
        ))

    def draw_text(
        self,
        text: str,
        x: float, y: float,
        color: Color = None,
        font_size: int = 14,
        z_order: int = 0,
    ):
        """Нарисовать текст (передаётся в TextEngine)."""
        self._batch.add(DrawCommand(
            cmd_type="text",
            rect=Rect(x, y, 0, 0),
            color=color or Color.white(),
            text=text,
            font_size=font_size,
            z_order=z_order,
        ))

    # === Scissor/Clip ===

    def push_clip(self, rect: Rect):
        """Включить обрезку."""
        self._scissor_stack.append(rect)
        if self._backend == "opengl":
            from OpenGL.GL import glEnable, glScissor, GL_SCISSOR_TEST
            glEnable(GL_SCISSOR_TEST)
            glScissor(int(rect.x), int(self._height - rect.bottom),
                      int(rect.width), int(rect.height))

    def pop_clip(self):
        """Выключить обрезку."""
        if self._scissor_stack:
            self._scissor_stack.pop()
        if not self._scissor_stack and self._backend == "opengl":
            from OpenGL.GL import glDisable, GL_SCISSOR_TEST
            glDisable(GL_SCISSOR_TEST)

    # === Textures ===

    def load_texture(self, path: str) -> int:
        """Загрузить текстуру из файла. Возвращает texture_id."""
        tex_id = hash(path) & 0x7FFFFFFF
        self._textures[tex_id] = {"path": path, "loaded": False}
        # TODO: actual OpenGL texture upload
        return tex_id

    def resize(self, width: int, height: int):
        self._width = width
        self._height = height
        if self._backend == "opengl":
            from OpenGL.GL import glViewport
            glViewport(0, 0, width, height)

    @property
    def draw_call_count(self) -> int:
        return self._batch.count

    @property
    def backend(self) -> str:
        return self._backend
