"""BridEngine Profile Screen."""
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

class ProfileScreen(Screen):
    def __init__(self):
        super().__init__(name="profile")
        self.user = {"name": "Aysen", "bio": "13 y.o. dev from Yakutsk",
                      "emoji_status": "🚀", "peers_verified": 4}

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("chat")

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))
        cx = w // 2

        r.draw_circle(cx, 120, 48, color=Color.from_hex("7c5ce7"))
        r.draw_text(self.user["emoji_status"], cx - 8, 100, font_size=32)
        r.draw_text(self.user["name"], cx - 30, 185, color=Color.from_hex("f0f0f5"), font_size=22)
        r.draw_text(self.user["bio"], cx - 90, 215, color=Color.from_hex("8888a8"), font_size=14)

        items = [
            f"✅ {self.user['peers_verified']} verified peers",
            "🔐 E2E Encrypted",
            "📡 Mesh: 26 services",
            "🤖 AI: Ollama ready",
        ]
        iy = 270
        for item in items:
            r.draw_rect(cx - 150, iy, 300, 40, color=Color.from_hex("1e1e34"), corner_radius=8)
            r.draw_text(item, cx - 130, iy + 10, color=Color.from_hex("f0f0f5"), font_size=14)
            iy += 50

        r.draw_text("← ESC", 20, 20, color=Color.from_hex("555570"), font_size=13)
