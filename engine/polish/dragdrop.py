""""Drag & Drop — file drop zone for sending files."""


class DropZone:
    def __init__(self):
        self.active = False
        self.files = []

    def on_drag_enter(self):
        self.active = True

    def on_drag_leave(self):
        self.active = False
        self.files.clear()

    def on_drop(self, file_paths):
        self.active = False
        self.files = list(file_paths)
        return self.files

    def clear(self):
        self.files.clear()
        self.active = False
