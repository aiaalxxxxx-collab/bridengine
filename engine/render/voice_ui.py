"""BridEngine Voice UI — record, waveform, playback."""
import time, math
from engine.render.sdl2_backend import SDL2Backend, Color

class VoiceRecorder:
    def __init__(self):
        self.recording = False
        self.locked = False
        self.t0 = 0.0
        self.waveform = []

    def start(self):
        self.recording = True
        self.t0 = time.time()
        self.waveform = []

    def stop(self) -> float:
        self.recording = False
        return time.time() - self.t0

    def cancel(self):
        self.recording = False
        self.waveform = []

    @property
    def duration(self) -> float:
        return time.time() - self.t0 if self.recording else 0

    def paint(self, r: SDL2Backend, x: int, y: int, w: int):
        if not self.recording:
            return
        dur = self.duration
        r.draw_rect(x, y, w, 44, color=Color.from_hex("1e1e34"), corner_radius=22)
        pulse = abs(math.sin(dur * 3)) * 4
        r.draw_circle(x + 24, y + 22, int(8 + pulse), color=Color.from_hex("f85149"))
        mins, secs = int(dur) // 60, int(dur) % 60
        r.draw_text(f"{mins}:{secs:02d}", x + 44, y + 12,
                    color=Color.from_hex("f85149"), font_size=16)
        if self.locked:
            r.draw_text("🔒 Locked", x + 110, y + 14,
                        color=Color.from_hex("ffa502"), font_size=13)
        else:
            r.draw_text("⬆ Lock  ⬅ Cancel", x + 110, y + 14,
                        color=Color.from_hex("8888a8"), font_size=12)
        bx = x + 200
        for i in range(min(int(dur * 8), (w - 260) // 4)):
            bh = int(6 + abs(math.sin(i * 0.5 + dur)) * 14)
            r.draw_rect(bx + i * 4, y + 22 - bh // 2, 2, bh,
                        color=Color.from_hex("7c5ce7"))

class VoiceBubble:
    @staticmethod
    def paint(r: SDL2Backend, x: int, y: int, w: int, duration: float,
              playing: bool = False, progress: float = 0):
        r.draw_rect(x, y, w, 50, color=Color.from_hex("1e1e34"), corner_radius=14)
        icon = "⏸" if playing else "▶"
        r.draw_text(icon, x + 12, y + 14, color=Color.from_hex("7c5ce7"), font_size=18)
        bar_x, bar_w = x + 44, w - 100
        r.draw_rect(bar_x, y + 23, bar_w, 4, color=Color.from_hex("2c2c50"), corner_radius=2)
        r.draw_rect(bar_x, y + 23, int(bar_w * progress), 4,
                    color=Color.from_hex("7c5ce7"), corner_radius=2)
        for i in range(bar_w // 3):
            bh = int(3 + abs(math.sin(i * 0.3)) * 8)
            r.draw_rect(bar_x + i * 3, y + 10 - bh // 2 + 14, 2, bh,
                        color=Color.from_hex("a29bfe"))
        mins, secs = int(duration) // 60, int(duration) % 60
        r.draw_text(f"{mins}:{secs:02d}", x + w - 48, y + 16,
                    color=Color.from_hex("8888a8"), font_size=12)
        return 58
