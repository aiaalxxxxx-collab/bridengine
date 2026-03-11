""""Photo Pipeline — pick, compress, preview, send, editor."""
import os


class PhotoProcessor:
    MAX_SIZE = 2048  # max dimension
    QUALITY = 85

    def compress(self, input_path, output_path=None):
        try:
            from PIL import Image
            img = Image.open(input_path)

            # Resize if needed
            w, h = img.size
            if max(w, h) > self.MAX_SIZE:
                ratio = self.MAX_SIZE / max(w, h)
                img = img.resize((int(w*ratio), int(h*ratio)), Image.LANCZOS)

            out = output_path or input_path + ".compressed.jpg"
            img.save(out, "JPEG", quality=self.QUALITY, optimize=True)
            return out
        except ImportError:
            return input_path

    def thumbnail(self, input_path, size=(128, 128)):
        try:
            from PIL import Image
            img = Image.open(input_path)
            img.thumbnail(size, Image.LANCZOS)
            out = input_path + ".thumb.jpg"
            img.save(out, "JPEG", quality=60)
            return out
        except ImportError:
            return None


class PhotoEditor:
    TOOLS = ["crop", "adjust", "draw", "text", "sticker", "filter", "blur"]

    def __init__(self):
        self.active_tool = None
        self.edits = []

    def apply(self, tool, params):
        self.edits.append({"tool": tool, "params": params})

    def undo(self):
        if self.edits:
            return self.edits.pop()

    def export(self, img_path):
        # Apply edits chain
        return img_path
