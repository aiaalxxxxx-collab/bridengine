"""
BOSS 10: ANIMATION ENGINE — Жизнь в UI.
Tween, spring physics, scroll physics, page transitions.
"""
import math
import time
from typing import Any, Callable, Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum, auto


class EaseType(Enum):
    LINEAR = auto()
    EASE_IN = auto()
    EASE_OUT = auto()
    EASE_IN_OUT = auto()
    EASE_OUT_BACK = auto()
    EASE_OUT_BOUNCE = auto()


def ease(t: float, ease_type: EaseType) -> float:
    """Easing функция. t = 0..1 → 0..1"""
    t = max(0.0, min(1.0, t))
    if ease_type == EaseType.LINEAR:
        return t
    elif ease_type == EaseType.EASE_IN:
        return t * t * t
    elif ease_type == EaseType.EASE_OUT:
        return 1 - (1 - t) ** 3
    elif ease_type == EaseType.EASE_IN_OUT:
        return 3 * t * t - 2 * t * t * t
    elif ease_type == EaseType.EASE_OUT_BACK:
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
    elif ease_type == EaseType.EASE_OUT_BOUNCE:
        if t < 1 / 2.75:
            return 7.5625 * t * t
        elif t < 2 / 2.75:
            t -= 1.5 / 2.75
            return 7.5625 * t * t + 0.75
        elif t < 2.5 / 2.75:
            t -= 2.25 / 2.75
            return 7.5625 * t * t + 0.9375
        else:
            t -= 2.625 / 2.75
            return 7.5625 * t * t + 0.984375
    return t


@dataclass
class Tween:
    """
    Анимация значения от start до end за duration.
    animate(widget, "opacity", 0->1, 300ms, ease_out)
    """
    target: Any = None
    property_name: str = ""
    start_value: float = 0
    end_value: float = 1
    duration_ms: float = 300
    ease_type: EaseType = EaseType.EASE_OUT
    delay_ms: float = 0
    on_complete: Optional[Callable] = None

    # Internal state
    _elapsed: float = 0
    _started: bool = False
    _finished: bool = False

    def update(self, dt_ms: float) -> bool:
        """Обновить анимацию. Возвращает True если активна."""
        if self._finished:
            return False

        if self.delay_ms > 0 and not self._started:
            self.delay_ms -= dt_ms
            if self.delay_ms > 0:
                return True
            self._started = True

        self._elapsed += dt_ms
        t = min(self._elapsed / self.duration_ms, 1.0)
        eased = ease(t, self.ease_type)
        value = self.start_value + (self.end_value - self.start_value) * eased

        # Apply value
        if self.target and self.property_name:
            setattr(self.target, self.property_name, value)

        if t >= 1.0:
            self._finished = True
            if self.on_complete:
                self.on_complete()
            return False
        return True

    @property
    def progress(self) -> float:
        if self.duration_ms <= 0:
            return 1.0
        return min(self._elapsed / self.duration_ms, 1.0)

    @property
    def is_finished(self) -> bool:
        return self._finished

    def reset(self):
        self._elapsed = 0
        self._started = False
        self._finished = False


@dataclass
class Spring:
    """
    Spring physics — bounce, elastic.
    Как iOS sheet/dialog анимации.
    """
    target: Any = None
    property_name: str = ""
    target_value: float = 0
    stiffness: float = 200.0   # жёсткость пружины
    damping: float = 20.0      # затухание
    mass: float = 1.0
    velocity: float = 0.0
    on_complete: Optional[Callable] = None

    # Internal
    _current: float = 0
    _finished: bool = False
    _threshold: float = 0.01

    def set_initial(self, value: float):
        self._current = value

    def update(self, dt_ms: float) -> bool:
        """Обновить пружину."""
        if self._finished:
            return False

        dt = dt_ms / 1000.0  # в секунды
        displacement = self._current - self.target_value
        spring_force = -self.stiffness * displacement
        damping_force = -self.damping * self.velocity
        acceleration = (spring_force + damping_force) / self.mass
        self.velocity += acceleration * dt
        self._current += self.velocity * dt

        if self.target and self.property_name:
            setattr(self.target, self.property_name, self._current)

        if abs(displacement) < self._threshold and abs(self.velocity) < self._threshold:
            self._current = self.target_value
            self._finished = True
            if self.target and self.property_name:
                setattr(self.target, self.property_name, self.target_value)
            if self.on_complete:
                self.on_complete()
            return False
        return True

    @property
    def current_value(self) -> float:
        return self._current

    @property
    def is_finished(self) -> bool:
        return self._finished


@dataclass
class ScrollPhysics:
    """
    Scroll physics: momentum + rubber band.
    Как нативный скролл iOS/Android.
    """
    position: float = 0
    velocity: float = 0
    min_pos: float = 0
    max_pos: float = 1000
    friction: float = 0.95      # коэффициент трения
    rubber_band: float = 0.3    # коэффициент резинки
    _is_dragging: bool = False

    def start_drag(self):
        self._is_dragging = True
        self.velocity = 0

    def drag(self, delta: float):
        if self._is_dragging:
            # Rubber band за пределами
            if self.position < self.min_pos or self.position > self.max_pos:
                delta *= self.rubber_band
            self.position += delta

    def end_drag(self, velocity: float):
        self._is_dragging = False
        self.velocity = velocity

    def update(self, dt_ms: float) -> bool:
        """Обновить физику. Возвращает True если движется."""
        if self._is_dragging:
            return True

        dt = dt_ms / 1000.0

        # Rubber band snap back
        if self.position < self.min_pos:
            target = self.min_pos
            self.position += (target - self.position) * 0.15
            self.velocity *= 0.5
            if abs(self.position - target) < 0.5:
                self.position = target
                self.velocity = 0
                return False
            return True

        if self.position > self.max_pos:
            target = self.max_pos
            self.position += (target - self.position) * 0.15
            self.velocity *= 0.5
            if abs(self.position - target) < 0.5:
                self.position = target
                self.velocity = 0
                return False
            return True

        # Momentum
        self.position += self.velocity * dt
        self.velocity *= self.friction

        if abs(self.velocity) < 0.5:
            self.velocity = 0
            return False
        return True


class AnimationEngine:
    """
    Менеджер всех анимаций.
    """
    def __init__(self):
        self._tweens: List[Tween] = []
        self._springs: List[Spring] = []
        self._scrolls: List[ScrollPhysics] = []
        self._completed_count = 0

    def animate(
        self,
        target: Any,
        prop: str,
        start: float,
        end: float,
        duration_ms: float = 300,
        ease_type: EaseType = EaseType.EASE_OUT,
        delay_ms: float = 0,
        on_complete: Callable = None,
    ) -> Tween:
        """Создать tween анимацию."""
        tween = Tween(
            target=target, property_name=prop,
            start_value=start, end_value=end,
            duration_ms=duration_ms, ease_type=ease_type,
            delay_ms=delay_ms, on_complete=on_complete,
        )
        self._tweens.append(tween)
        return tween

    def spring(
        self,
        target: Any,
        prop: str,
        from_val: float,
        to_val: float,
        stiffness: float = 200,
        damping: float = 20,
        on_complete: Callable = None,
    ) -> Spring:
        """Создать spring анимацию."""
        s = Spring(
            target=target, property_name=prop,
            target_value=to_val, stiffness=stiffness,
            damping=damping, on_complete=on_complete,
        )
        s.set_initial(from_val)
        self._springs.append(s)
        return s

    def update(self, dt_ms: float):
        """Обновить все анимации."""
        # Tweens
        active_tweens = []
        for tween in self._tweens:
            if tween.update(dt_ms):
                active_tweens.append(tween)
            else:
                self._completed_count += 1
        self._tweens = active_tweens

        # Springs
        active_springs = []
        for spring in self._springs:
            if spring.update(dt_ms):
                active_springs.append(spring)
            else:
                self._completed_count += 1
        self._springs = active_springs

    @property
    def active_count(self) -> int:
        return len(self._tweens) + len(self._springs)

    @property
    def is_animating(self) -> bool:
        return self.active_count > 0

    def clear(self):
        self._tweens.clear()
        self._springs.clear()
