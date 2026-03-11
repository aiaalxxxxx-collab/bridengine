""""Glow Effects — accent glow, online pulse, active chat."""
import math, time
from engine.render.theme import COLORS


class GlowEffect:
    def __init__(self, color=COLORS["accent_glow"], radius=20, spread=4):
        self.color = color
        self.radius = radius
        self.spread = spread

    def render(self, draw, renderer, x, y, w, h):
        # Outer glow (expanded rect with alpha)
        draw.rounded_rect(renderer, x-self.spread, y-self.spread,
                         w+2*self.spread, h+2*self.spread,
                         self.color, rad=self.radius)


class PulseEffect:
    def __init__(self, color=COLORS["online"], period=2.0):
        self.color = color
        self.period = period

    @property
    def alpha(self):
        t = time.time() % self.period / self.period
        return 0.5 + 0.5 * math.sin(t * 2 * math.pi)

    def render(self, draw, renderer, cx, cy, base_radius=5):
        r = base_radius + 2 * self.alpha
        draw.circle(renderer, cx, cy, int(r), self.color)
