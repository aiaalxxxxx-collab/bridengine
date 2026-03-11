"""sdl2_backend.py — OOP wrapper over sdl2_renderer procedural API.

Bridges the gap between:
  - sdl2_renderer.py (real): draw_rect(renderer,...), render_text(renderer,font_mgr,...)
  - screen files (patches): r.draw_rect(...), r.draw_text(...)

All Screen subclasses call methods on SDL2Backend instance `r`.
"""
import ctypes, sys, time, os

try:
    import sdl2
    import sdl2.ext
    import sdl2.sdlttf as ttf
except ImportError:
    sdl2 = None

# Re-export Colors from sdl2_renderer for compatibility
try:
    from engine.render.sdl2_renderer import (
        Colors, FontManager, render_text, draw_rect,
        draw_rounded_rect, color_to_uint32,
    )
except ImportError:
    Colors = None
    FontManager = None
    render_text = None
    draw_rect = None
    draw_rounded_rect = None


class Color:
    """RGBA color that converts to SDL_Color on demand."""
    __slots__ = ("r", "g", "b", "a")

    def __init__(self, r=255, g=255, b=255, a=255):
        self.r = r
        self.g = g
        self.b = b
        self.a = a

    @classmethod
    def from_hex(cls, h: str) -> "Color":
        h = h.lstrip("#")
        if len(h) == 8:
            return cls(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16), int(h[6:8],16))
        if len(h) == 6:
            return cls(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16), 255)
        return cls(128, 128, 128, 255)

    def to_sdl(self):
        if sdl2:
            return sdl2.SDL_Color(self.r, self.g, self.b, self.a)
        return None


class SDL2Backend:
    """OOP facade over sdl2_renderer procedural functions.

    Usage in screens:
        def paint(self, r: SDL2Backend):
            r.draw_rect(10, 20, 200, 40, color=Color.from_hex("7c5ce7"))
            r.draw_text("Hello", 20, 28, color=Color.from_hex("f0f0f5"), font_size=14)
    """

    def __init__(self, width=1280, height=720, title="BridNet v2.0"):
        if not sdl2:
            raise RuntimeError("PySDL2 not installed")
        sdl2.ext.init()
        if ttf.TTF_Init() < 0:
            raise RuntimeError(f"TTF_Init: {ttf.TTF_GetError()}")
        self.window = sdl2.SDL_CreateWindow(
            title.encode("utf-8"),
            sdl2.SDL_WINDOWPOS_CENTERED, sdl2.SDL_WINDOWPOS_CENTERED,
            width, height,
            sdl2.SDL_WINDOW_SHOWN | sdl2.SDL_WINDOW_RESIZABLE,
        )
        self.renderer = sdl2.SDL_CreateRenderer(
            self.window, -1,
            sdl2.SDL_RENDERER_ACCELERATED | sdl2.SDL_RENDERER_PRESENTVSYNC,
        )
        self.font_mgr = FontManager()
        self.width = width
        self.height = height

    # ── primitives ──────────────────────────────────────

    def clear(self, color: "Color" = None):
        c = color or Color(13, 17, 23)
        sdl2.SDL_SetRenderDrawColor(self.renderer, c.r, c.g, c.b, c.a)
        sdl2.SDL_RenderClear(self.renderer)

    def present(self):
        sdl2.SDL_RenderPresent(self.renderer)

    def draw_rect(self, x, y, w, h, color: "Color" = None, corner_radius=0):
        c = color or Color(255, 255, 255)
        sdl_c = c.to_sdl()
        if corner_radius > 0 and draw_rounded_rect:
            draw_rounded_rect(self.renderer, x, y, w, h, sdl_c, radius=corner_radius)
        elif draw_rect:
            # call module-level draw_rect from sdl2_renderer
            _draw_rect_proc(self.renderer, x, y, w, h, sdl_c)
        else:
            sdl2.SDL_SetRenderDrawColor(self.renderer, c.r, c.g, c.b, c.a)
            sdl2.SDL_RenderFillRect(self.renderer, sdl2.SDL_Rect(x, y, w, h))

    def draw_text(self, text, x, y, color: "Color" = None, font_size=14):
        if not text:
            return (0, 0)
        c = color or Color(230, 237, 243)
        sdl_c = c.to_sdl()
        if render_text:
            return render_text(self.renderer, self.font_mgr, str(text), x, y,
                               size=font_size, color=sdl_c)
        return (0, 0)

    def draw_circle(self, cx, cy, radius, color: "Color" = None):
        c = color or Color(255, 255, 255)
        sdl2.SDL_SetRenderDrawColor(self.renderer, c.r, c.g, c.b, c.a)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx * dx + dy * dy <= radius * radius:
                    sdl2.SDL_RenderDrawPoint(self.renderer, cx + dx, cy + dy)

    def draw_line(self, x1, y1, x2, y2, color: "Color" = None):
        c = color or Color(255, 255, 255)
        sdl2.SDL_SetRenderDrawColor(self.renderer, c.r, c.g, c.b, c.a)
        sdl2.SDL_RenderDrawLine(self.renderer, x1, y1, x2, y2)

    def destroy(self):
        if hasattr(self, "font_mgr") and self.font_mgr:
            self.font_mgr.close()
        sdl2.SDL_DestroyRenderer(self.renderer)
        sdl2.SDL_DestroyWindow(self.window)
        sdl2.ext.quit()


# Avoid name clash: module-level draw_rect from sdl2_renderer
# vs our method SDL2Backend.draw_rect
_draw_rect_proc = draw_rect
