"""BridEngine Mesh Dashboard Screen — node graph + stats."""
import time, math
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

TRANSPORTS = [
    ("WiFi",  "2ed573", 12),
    ("BLE",   "58a6ff", 8),
    ("TCP",   "8888a8", 6),
    ("LoRa",  "ffa502", 4),
    ("Tor",   "a29bfe", 3),
]

class MeshDashboardScreen(Screen):
    def __init__(self):
        super().__init__(name="mesh")
        self.t0 = time.time()

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("chat")

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value
        t = time.time() - self.t0

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))
        r.draw_text("📡 Mesh Dashboard", 20, 20, color=Color.from_hex("7c5ce7"), font_size=22)
        r.draw_text("← ESC", w - 80, 20, color=Color.from_hex("555570"), font_size=13)

        cx, cy = w // 2, h // 2 - 30
        r.draw_circle(cx, cy, 8, color=Color.from_hex("7c5ce7"))
        r.draw_text("ME", cx - 10, cy - 6, color=Color.from_hex("f0f0f5"), font_size=11)

        for i, (name, color, count) in enumerate(TRANSPORTS):
            angle = (i / len(TRANSPORTS)) * 2 * math.pi + t * 0.1
            dist = 120 + math.sin(t * 0.5 + i) * 20
            nx = int(cx + math.cos(angle) * dist)
            ny = int(cy + math.sin(angle) * dist)
            r.draw_line(cx, cy, nx, ny, color=Color.from_hex(color))
            r.draw_circle(nx, ny, 6, color=Color.from_hex(color))
            r.draw_text(f"{name}({count})", nx + 10, ny - 6,
                        color=Color.from_hex(color), font_size=12)

        stats_y = h - 160
        stats = [
            ("Peers Online", "26"),
            ("Messages Relayed", "1,847"),
            ("Avg RTT", "12ms"),
            ("DTN Queue", "3"),
            ("Rank", "⭐ Hero"),
        ]
        sx = 40
        for label, val in stats:
            r.draw_rect(sx, stats_y, 200, 50, color=Color.from_hex("12121e"), corner_radius=8)
            r.draw_text(label, sx + 12, stats_y + 8, color=Color.from_hex("8888a8"), font_size=12)
            r.draw_text(val, sx + 12, stats_y + 26, color=Color.from_hex("f0f0f5"), font_size=16)
            sx += 220

        r.draw_text("SOS: Hold S for 3s", 20, h - 30, color=Color.from_hex("f85149"), font_size=12)
