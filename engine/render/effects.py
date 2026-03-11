"""BridEngine Effects — send animation, confetti, typewriter."""
import time, math, random
from engine.render.sdl2_backend import SDL2Backend, Color

class Confetti:
    def __init__(self):
        self.active = False
        self.particles = []
        self.t0 = 0

    def trigger(self, x: int, y: int):
        self.active = True
        self.t0 = time.time()
        self.particles = [
            {"x": x + random.randint(-20, 20), "y": y,
             "vx": random.uniform(-3, 3), "vy": random.uniform(-8, -2),
             "color": random.choice(["7c5ce7","a29bfe","2ed573","ffa502","f85149","58a6ff"]),
             "size": random.randint(3, 6)}
            for _ in range(40)
        ]

    def paint(self, r: SDL2Backend):
        if not self.active:
            return
        dt = time.time() - self.t0
        if dt > 2.0:
            self.active = False
            return
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.15
            alpha = max(0, int(255 * (1 - dt / 2.0)))
            r.draw_rect(int(p["x"]), int(p["y"]), p["size"], p["size"],
                        color=Color.from_hex(p["color"]), corner_radius=1)

class SendAnimation:
    def __init__(self):
        self.active = False
        self.x = 0
        self.y_start = 0
        self.y_end = 0
        self.t0 = 0
        self.text = ""

    def trigger(self, text: str, x: int, y_start: int, y_end: int):
        self.active = True
        self.text = text
        self.x = x
        self.y_start = y_start
        self.y_end = y_end
        self.t0 = time.time()

    def paint(self, r: SDL2Backend):
        if not self.active:
            return
        t = min((time.time() - self.t0) / 0.3, 1.0)
        if t >= 1.0:
            self.active = False
            return
        ease = 1 - (1 - t) ** 3
        y = int(self.y_start + (self.y_end - self.y_start) * ease)
        alpha = int(255 * (0.3 + 0.7 * t))
        r.draw_rect(self.x, y, 200, 36,
                    color=Color.from_hex("7c5ce7"), corner_radius=14)
        r.draw_text(self.text, self.x + 14, y + 8,
                    color=Color.from_hex("f0f0f5"), font_size=14)

class TypingDots:
    @staticmethod
    def paint(r: SDL2Backend, x: int, y: int):
        t = time.time()
        for i in range(3):
            bounce = abs(math.sin(t * 4 + i * 0.8)) * 6
            r.draw_circle(x + i * 12, int(y - bounce), 3,
                          color=Color.from_hex("8888a8"))
