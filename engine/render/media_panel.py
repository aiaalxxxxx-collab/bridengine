"""BridEngine Media Panel — photo picker, stickers, file viewer."""
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

class MediaPanel:
    def __init__(self):
        self.visible = False
        self.tab = "photo"  # photo | sticker | gif | file
        self.items = []
        self.selected = []

    def toggle(self):
        self.visible = not self.visible

    def select(self, idx: int):
        if idx in self.selected:
            self.selected.remove(idx)
        elif len(self.selected) < 10:
            self.selected.append(idx)

    def paint(self, r: SDL2Backend, x: int, y: int, w: int, h: int):
        if not self.visible:
            return
        r.draw_rect(x, y, w, h, color=Color.from_hex("12121e"), corner_radius=12)
        tabs = [("📷 Photo","photo"),("😊 Sticker","sticker"),("GIF","gif"),("📎 File","file")]
        tx = x + 12
        for label, tid in tabs:
            c = "7c5ce7" if self.tab == tid else "555570"
            r.draw_text(label, tx, y + 8, color=Color.from_hex(c), font_size=13)
            tx += 100
        grid_y = y + 40
        cols = 4
        cell = (w - 24) // cols
        for i in range(12):
            gx = x + 12 + (i % cols) * cell
            gy = grid_y + (i // cols) * cell
            bg = "7c5ce730" if i in self.selected else "1e1e34"
            r.draw_rect(gx + 2, gy + 2, cell - 4, cell - 4,
                        color=Color.from_hex(bg), corner_radius=6)
            r.draw_text(f"📄{i+1}", gx + 10, gy + cell // 2 - 8,
                        color=Color.from_hex("8888a8"), font_size=12)
        if self.selected:
            r.draw_rect(x + w - 60, y + h - 40, 48, 32,
                        color=Color.from_hex("7c5ce7"), corner_radius=16)
            r.draw_text(f"➤{len(self.selected)}", x + w - 52, y + h - 34,
                        color=Color.from_hex("f0f0f5"), font_size=13)
