""""Message Effects — spoiler blur, slow reveal typewriter."""
import time


class SpoilerText:
    def __init__(self, text):
        self.text = text
        self.revealed = False

    def tap(self):
        self.revealed = True

    @property
    def display(self):
        if self.revealed:
            return self.text
        return "█" * len(self.text)


class SlowReveal:
    def __init__(self, text, chars_per_sec=20):
        self.text = text
        self.speed = chars_per_sec
        self._start = time.time()

    @property
    def display(self):
        elapsed = time.time() - self._start
        chars = int(elapsed * self.speed)
        return self.text[:chars]

    @property
    def complete(self):
        elapsed = time.time() - self._start
        return int(elapsed * self.speed) >= len(self.text)
