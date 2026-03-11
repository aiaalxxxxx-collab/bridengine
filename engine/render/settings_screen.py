"""BridEngine Settings Screen."""
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

SECTIONS = [
    ("👤 Account",       ["Username", "Phone", "Email", "Delete Account"]),
    ("🔒 Privacy",       ["Last Seen", "Profile Photo", "Groups", "Calls", "Forwarding"]),
    ("🔔 Notifications", ["Messages", "Groups", "Channels", "Calls", "DND Schedule"]),
    ("💬 Chat",          ["Font Size", "Bubble Style", "Send by Enter", "Auto-Download"]),
    ("📊 Data",          ["Storage", "Network", "Cache", "Export Data"]),
    ("🎨 Appearance",    ["Theme", "Wallpaper", "Font", "Accent Color"]),
    ("🌐 Language",      ["App Language", "Translate", "Spell Check"]),
]

class SettingsScreen(Screen):
    def __init__(self):
        super().__init__(name="settings")
        self.scroll_y = 0.0
        self.selected_section = -1

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("chat")

    def on_scroll(self, dx, dy):
        self.scroll_y = max(0, self.scroll_y - dy * 30)

    def on_mouse_down(self, x, y, button):
        if x < 280:
            idx = (y - 80 + int(self.scroll_y)) // 48
            if 0 <= idx < len(SECTIONS):
                self.selected_section = idx

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))
        r.draw_text("⚙ Settings", 20, 20, color=Color.from_hex("7c5ce7"), font_size=22)
        r.draw_text("← ESC to go back", 20, 50, color=Color.from_hex("555570"), font_size=12)

        sy = 80
        for i, (name, _) in enumerate(SECTIONS):
            is_sel = i == self.selected_section
            if is_sel:
                r.draw_rect(8, sy, 264, 42, color=Color.from_hex("1e1e34"), corner_radius=8)
            c = "f0f0f5" if is_sel else "8888a8"
            r.draw_text(name, 20, sy + 10, color=Color.from_hex(c), font_size=15)
            sy += 48

        r.draw_rect(279, 0, 1, h, color=Color.from_hex("2c2c50"))

        if 0 <= self.selected_section < len(SECTIONS):
            name, items = SECTIONS[self.selected_section]
            r.draw_text(name, 300, 20, color=Color.from_hex("f0f0f5"), font_size=20)
            iy = 70
            for item in items:
                r.draw_rect(300, iy, w - 320, 44, color=Color.from_hex("12121e"), corner_radius=8)
                r.draw_text(item, 316, iy + 12, color=Color.from_hex("8888a8"), font_size=14)
                r.draw_text("›", w - 40, iy + 10, color=Color.from_hex("555570"), font_size=18)
                iy += 52

        r.draw_text("BridNet v2.0 • by Aysen, 13, Yakutsk • MIT", 300, h - 30,
                    color=Color.from_hex("555570"), font_size=11)
