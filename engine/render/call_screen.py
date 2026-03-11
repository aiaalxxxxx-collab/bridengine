"""BridEngine Call UI — incoming, active, video."""
import time, math
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

class CallScreen(Screen):
    def __init__(self):
        super().__init__(name="call")
        self.state = "idle"  # idle | incoming | active | ended
        self.peer_name = ""
        self.peer_emoji = ""
        self.video = False
        self.muted = False
        self.speaker = False
        self.t0 = 0.0
        self.recording = False

    def start_incoming(self, name: str, emoji: str = "", video: bool = False):
        self.state = "incoming"
        self.peer_name = name
        self.peer_emoji = emoji
        self.video = video

    def accept(self):
        self.state = "active"
        self.t0 = time.time()

    def decline(self):
        self.state = "ended"

    def end(self):
        self.state = "ended"

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_RETURN and self.state == "incoming":
            self.accept()
        elif sym == sdl2.SDLK_ESCAPE:
            if self.state == "active":
                self.end()
            else:
                self.navigate("chat")
        elif sym == sdl2.SDLK_m:
            self.muted = not self.muted

    @property
    def duration(self) -> str:
        if self.state != "active":
            return ""
        d = int(time.time() - self.t0)
        return f"{d // 60}:{d % 60:02d}"

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value
        cx = w // 2
        t = time.time()

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))

        if self.state == "incoming":
            pulse = abs(math.sin(t * 2)) * 8
            r.draw_circle(cx, 200, int(56 + pulse), color=Color.from_hex("7c5ce730"))
            r.draw_circle(cx, 200, 48, color=Color.from_hex("7c5ce7"))
            r.draw_text(self.peer_emoji or "📞", cx - 16, 180, font_size=28)
            r.draw_text(self.peer_name, cx - 40, 270, color=Color.from_hex("f0f0f5"), font_size=22)
            call_type = "Video Call" if self.video else "Voice Call"
            r.draw_text(f"Incoming {call_type}...", cx - 70, 300,
                        color=Color.from_hex("8888a8"), font_size=15)
            r.draw_circle(cx - 80, h - 120, 32, color=Color.from_hex("2ed573"))
            r.draw_text("✓", cx - 88, h - 130, color=Color.from_hex("f0f0f5"), font_size=20)
            r.draw_circle(cx + 80, h - 120, 32, color=Color.from_hex("f85149"))
            r.draw_text("✕", cx + 72, h - 130, color=Color.from_hex("f0f0f5"), font_size=20)

        elif self.state == "active":
            r.draw_circle(cx, 180, 48, color=Color.from_hex("7c5ce7"))
            r.draw_text(self.peer_emoji or "📞", cx - 16, 160, font_size=28)
            r.draw_text(self.peer_name, cx - 40, 250, color=Color.from_hex("f0f0f5"), font_size=22)
            r.draw_text(self.duration, cx - 20, 280, color=Color.from_hex("2ed573"), font_size=18)
            if self.recording:
                r.draw_circle(cx + 60, 285, 4, color=Color.from_hex("f85149"))
            btns = [
                ("🔇" if self.muted else "🎤", "mute"),
                ("🔊", "speaker"),
                ("📹" if self.video else "📷", "video"),
                ("🔴", "end"),
            ]
            bx = cx - len(btns) * 35
            by = h - 100
            for icon, _ in btns:
                r.draw_circle(bx, by, 28, color=Color.from_hex("1e1e34"))
                r.draw_text(icon, bx - 10, by - 10, font_size=18)
                bx += 70

        elif self.state == "ended":
            r.draw_text("Call Ended", cx - 50, h // 2, color=Color.from_hex("8888a8"), font_size=20)
