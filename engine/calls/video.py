""""Video Call — camera track, PiP self-view, toggle."""
import time


class VideoCall:
    def __init__(self, voice_call):
        self.voice = voice_call
        self.camera_on = True
        self.pip_visible = True
        self.front_camera = True

    def toggle_camera(self):
        self.camera_on = not self.camera_on

    def switch_camera(self):
        self.front_camera = not self.front_camera

    def toggle_pip(self):
        self.pip_visible = not self.pip_visible

    @property
    def state(self):
        return self.voice.state

    @property
    def duration_str(self):
        return self.voice.duration_str
