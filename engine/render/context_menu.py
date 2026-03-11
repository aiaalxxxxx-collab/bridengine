"""BridEngine Context Menu — long press on message bubble."""
from engine.render.sdl2_backend import SDL2Backend, Color

MENU_ITEMS = [
    ("↩ Reply",     "reply"),
    ("❝ Quote",     "quote"),
    ("➤ Forward",   "forward"),
    ("✏ Edit",      "edit"),
    ("🗑 Delete",    "delete"),
    ("📋 Copy",     "copy"),
    ("🔖 Bookmark", "bookmark"),
    ("🌐 Translate","translate"),
    ("⏰ Remind",   "remind"),
    ("☑ Select",    "select"),
]

class ContextMenu:
    def __init__(self):
        self.visible = False
        self.x = 0
        self.y = 0
        self.msg_id = None
        self.hover_idx = -1
        self._w = 200
        self._item_h = 36

    def show(self, x: int, y: int, msg_id):
        self.visible = True
        self.x = x
        self.y = y
        self.msg_id = msg_id
        self.hover_idx = -1

    def hide(self):
        self.visible = False
        self.msg_id = None

    def hit_test(self, mx: int, my: int) -> str:
        if not self.visible:
            return ""
        if self.x <= mx <= self.x + self._w:
            idx = (my - self.y) // self._item_h
            if 0 <= idx < len(MENU_ITEMS):
                return MENU_ITEMS[idx][1]
        self.hide()
        return ""

    def on_mouse_move(self, mx: int, my: int):
        if not self.visible:
            return
        if self.x <= mx <= self.x + self._w:
            self.hover_idx = (my - self.y) // self._item_h
        else:
            self.hover_idx = -1

    def paint(self, r: SDL2Backend):
        if not self.visible:
            return
        total_h = len(MENU_ITEMS) * self._item_h + 8
        r.draw_rect(self.x - 2, self.y - 2, self._w + 4, total_h + 4,
                    color=Color(0, 0, 0, 80), corner_radius=12)
        r.draw_rect(self.x, self.y, self._w, total_h,
                    color=Color.from_hex("1e1e34"), corner_radius=10)
        iy = self.y + 4
        for i, (label, _) in enumerate(MENU_ITEMS):
            if i == self.hover_idx:
                r.draw_rect(self.x + 4, iy, self._w - 8, self._item_h - 2,
                            color=Color.from_hex("262645"), corner_radius=6)
            r.draw_text(label, self.x + 16, iy + 8,
                        color=Color.from_hex("f0f0f5"), font_size=14)
            iy += self._item_h
