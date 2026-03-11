""""Send Animations — bubble fly, sticker bounce, confetti, thanos snap."""
import time, random, math


class SendAnimation:
    def __init__(self, anim_type="fly", start_x=0, start_y=0, end_x=0, end_y=0):
        self.type = anim_type
        self.sx, self.sy = start_x, start_y
        self.ex, self.ey = end_x, end_y
        self.start_time = time.time()
        self.duration = 0.3  # seconds

    @property
    def progress(self):
        t = (time.time() - self.start_time) / self.duration
        return min(t, 1.0)

    @property
    def position(self):
        p = self.progress
        ease = 1 - (1 - p) ** 3  # ease_out
        x = self.sx + (self.ex - self.sx) * ease
        y = self.sy + (self.ey - self.sy) * ease
        return x, y

    @property
    def done(self):
        return self.progress >= 1.0


class CheckmarkAnimation:
    STAGES = ["sent", "delivered", "read"]

    def __init__(self):
        self.stage = 0
        self._ts = time.time()

    def advance(self):
        self.stage = min(self.stage + 1, 2)

    @property
    def icon(self):
        return ["✓", "✓✓", "✓✓"][ self.stage]

    @property
    def color(self):
        return ["#888", "#888", "#7c5ce7"][self.stage]


class ThanosSnap:
    def __init__(self, x, y, w, h):
        self.particles = []
        for _ in range(30):
            self.particles.append({
                "x": x + random.random() * w,
                "y": y + random.random() * h,
                "vx": random.uniform(-2, 2),
                "vy": random.uniform(-3, 0),
                "alpha": 1.0,
                "size": random.randint(2, 5),
            })

    def update(self, dt):
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["alpha"] -= dt * 1.5
        self.particles = [p for p in self.particles if p["alpha"] > 0]

    @property
    def done(self):
        return len(self.particles) == 0
