""""Screen Sharing — capture screen, encode, stream."""
import time


class ScreenShare:
    def __init__(self):
        self.active = False
        self.fps = 15
        self._frame_count = 0

    def start(self):
        self.active = True
        self._frame_count = 0

    def stop(self):
        self.active = False

    def capture_frame(self):
        if not self.active:
            return None
        try:
            import mss
            with mss.mss() as sct:
                frame = sct.grab(sct.monitors[1])
                self._frame_count += 1
                return bytes(frame.rgb)
        except ImportError:
            return None

    @property
    def frame_count(self):
        return self._frame_count
