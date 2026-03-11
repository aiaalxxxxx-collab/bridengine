"""BridEngine Empty States — welcome, loading, no results."""
from engine.render.sdl2_backend import SDL2Backend, Color

class EmptyState:
    @staticmethod
    def welcome(r: SDL2Backend, cx: int, cy: int):
        r.draw_circle(cx, cy - 40, 32, color=Color.from_hex("7c5ce7"))
        r.draw_text("B", cx - 10, cy - 54, color=Color.from_hex("f0f0f5"), font_size=28)
        r.draw_text("BridNet", cx - 35, cy + 8, color=Color.from_hex("f0f0f5"), font_size=20)
        r.draw_text("E2E encrypted • Mesh ready", cx - 100, cy + 36,
                    color=Color.from_hex("555570"), font_size=13)
        btns = ["💬 New Chat", "👥 Join Group", "📡 Mesh Map"]
        by = cy + 70
        for b in btns:
            r.draw_rect(cx - 80, by, 160, 36,
                        color=Color.from_hex("1e1e34"), corner_radius=18)
            r.draw_text(b, cx - 50, by + 8, color=Color.from_hex("a29bfe"), font_size=14)
            by += 46

    @staticmethod
    def no_messages(r: SDL2Backend, cx: int, cy: int):
        r.draw_text("💬", cx - 12, cy - 20, font_size=32)
        r.draw_text("No messages yet", cx - 60, cy + 20,
                    color=Color.from_hex("555570"), font_size=15)
        r.draw_text("Start the conversation!", cx - 80, cy + 44,
                    color=Color.from_hex("8888a8"), font_size=13)

    @staticmethod
    def loading(r: SDL2Backend, cx: int, cy: int):
        import time, math
        t = time.time()
        for i in range(3):
            alpha = int(128 + 127 * math.sin(t * 3 + i))
            r.draw_rect(cx - 80 + i * 60, cy, 50, 12,
                        color=Color(100, 100, 140, alpha), corner_radius=6)
