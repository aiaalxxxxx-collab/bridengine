""""Touch Gestures — long press, swipe, double tap, pinch, drag."""
import time


class GestureDetector:
    LONG_PRESS_MS = 500
    DOUBLE_TAP_MS = 300
    SWIPE_THRESHOLD = 50

    def __init__(self):
        self._press_start = 0
        self._last_tap = 0
        self._start_x = 0
        self._start_y = 0
        self._handlers = {}

    def on(self, gesture, handler):
        self._handlers[gesture] = handler

    def on_press(self, x, y):
        self._press_start = time.time()
        self._start_x = x
        self._start_y = y

    def on_release(self, x, y):
        duration = (time.time() - self._press_start) * 1000
        dx = x - self._start_x
        dy = y - self._start_y

        if duration > self.LONG_PRESS_MS:
            self._emit("long_press", x, y)
        elif abs(dx) > self.SWIPE_THRESHOLD:
            if dx > 0:
                self._emit("swipe_right", x, y)
            else:
                self._emit("swipe_left", x, y)
        else:
            now = time.time()
            if (now - self._last_tap) * 1000 < self.DOUBLE_TAP_MS:
                self._emit("double_tap", x, y)
            else:
                self._emit("tap", x, y)
            self._last_tap = now

    def _emit(self, gesture, x, y):
        if gesture in self._handlers:
            self._handlers[gesture](x, y)


GESTURE_MAP = {
    "long_press": "Context menu (react/reply/edit/delete/forward)",
    "swipe_right": "Reply to message",
    "swipe_left": "Action menu",
    "double_tap": "Quick reaction ❤️",
    "pinch_zoom": "Zoom image",
    "drag": "Reorder / drag-drop file",
    "pull_down": "Refresh / load older messages",
}
