"""BridEngine Social UI — stories, polls, games, collab."""
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen
import time, math

class SocialScreen(Screen):
    def __init__(self):
        super().__init__(name="social")
        self.tab = "stories"

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("chat")
        elif sym == sdl2.SDLK_1: self.tab = "stories"
        elif sym == sdl2.SDLK_2: self.tab = "polls"
        elif sym == sdl2.SDLK_3: self.tab = "games"

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value
        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))
        r.draw_text("🎭 Social", 20, 14, color=Color.from_hex("7c5ce7"), font_size=20)
        tabs = [("1:Stories","stories"),("2:Polls","polls"),("3:Games","games")]
        tx = 140
        for label, tid in tabs:
            c = "7c5ce7" if self.tab == tid else "555570"
            r.draw_text(label, tx, 16, color=Color.from_hex(c), font_size=14)
            tx += 100
        if self.tab == "stories":
            self._paint_stories(r, w, h)
        elif self.tab == "polls":
            self._paint_polls(r, w, h)
        elif self.tab == "games":
            self._paint_games(r, w, h)

    def _paint_stories(self, r, w, h):
        names = ["Alice 🔐","Bob 📡","Devs 💻","Urui 🤖"]
        sx = 30
        for name in names:
            r.draw_circle(sx + 28, 90, 30, color=Color.from_hex("7c5ce7"))
            r.draw_circle(sx + 28, 90, 26, color=Color.from_hex("0d0d15"))
            r.draw_text(name[0], sx + 20, 78, color=Color.from_hex("f0f0f5"), font_size=18)
            r.draw_text(name, sx + 4, 128, color=Color.from_hex("8888a8"), font_size=11)
            sx += 80
        r.draw_rect(30, 160, w - 60, 300, color=Color.from_hex("1e1e34"), corner_radius=12)
        r.draw_text("Story Viewer", 50, 280, color=Color.from_hex("555570"), font_size=18)

    def _paint_polls(self, r, w, h):
        r.draw_text("📊 Active Poll", 30, 60, color=Color.from_hex("f0f0f5"), font_size=16)
        r.draw_text("Best transport?", 30, 90, color=Color.from_hex("8888a8"), font_size=14)
        opts = [("WiFi",65),("BLE",20),("LoRa",10),("Tor",5)]
        oy = 120
        for opt, pct in opts:
            bw = int((w - 100) * pct / 100)
            r.draw_rect(30, oy, w - 60, 36, color=Color.from_hex("12121e"), corner_radius=8)
            r.draw_rect(30, oy, bw, 36, color=Color.from_hex("7c5ce730"), corner_radius=8)
            r.draw_text(f"{opt} — {pct}%", 42, oy + 8, color=Color.from_hex("f0f0f5"), font_size=14)
            oy += 46

    def _paint_games(self, r, w, h):
        t = time.time()
        games = ["🎲 Dice","🎯 Darts","🏀 Basketball","🎰 Slots"]
        gx = 40
        for g in games:
            r.draw_rect(gx, 70, 120, 80, color=Color.from_hex("1e1e34"), corner_radius=12)
            bounce = abs(math.sin(t * 2 + gx * 0.01)) * 4
            r.draw_text(g, gx + 10, 90 - int(bounce), color=Color.from_hex("f0f0f5"), font_size=16)
            gx += 140
