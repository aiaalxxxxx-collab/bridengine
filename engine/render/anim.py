""""Animation System — hover, slide, bounce, confetti."""
import time, math

class Easing:
    @staticmethod
    def ease_out(t): return 1 - (1 - t) ** 3
    @staticmethod
    def ease_in(t): return t ** 3
    @staticmethod
    def ease_in_out(t): return 3*t*t - 2*t*t*t
    @staticmethod
    def bounce_out(t):
        if t < 1/2.75: return 7.5625*t*t
        elif t < 2/2.75: t -= 1.5/2.75; return 7.5625*t*t + 0.75
        elif t < 2.5/2.75: t -= 2.25/2.75; return 7.5625*t*t + 0.9375
        else: t -= 2.625/2.75; return 7.5625*t*t + 0.984375
    @staticmethod
    def ease_out_back(t): c = 1.70158; return 1 + (c+1)*(t-1)**3 + c*(t-1)**2


class Animation:
    def __init__(self, duration_ms, easing_fn=Easing.ease_out):
        self.duration = duration_ms / 1000.0
        self.easing = easing_fn
        self._start = 0
        self._running = False

    def start(self):
        self._start = time.time()
        self._running = True

    @property
    def value(self):
        if not self._running: return 1.0
        t = (time.time() - self._start) / self.duration
        if t >= 1.0:
            self._running = False
            return 1.0
        return self.easing(t)

    @property
    def running(self): return self._running


class TypingDots:
    def __init__(self):
        self._start = time.time()

    def get_offsets(self):
        t = time.time() - self._start
        return [math.sin(t * 4 + i * 0.5) * 3 for i in range(3)]


class ConfettiParticle:
    def __init__(self, x, y):
        import random
        self.x, self.y = x, y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-8, -2)
        self.color = random.choice(["#7c5ce7","#a29bfe","#2ed573","#ffa502","#ff4757"])
        self.life = 1.0

    def update(self, dt):
        self.x += self.vx
        self.y += self.vy
        self.vy += 15 * dt  # gravity
        self.life -= dt * 0.8
