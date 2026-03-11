""""BridNet Design Tokens — DIZAIN.txt D1-D10."""

COLORS = {
    "bg_deep": "#0d0d15",
    "bg_sidebar": "#12121e",
    "bg_main": "#16162a",
    "bg_surface": "#1e1e34",
    "bg_hover": "#262645",
    "bg_active": "#2c2c50",
    "accent": "#7c5ce7",
    "accent_light": "#a29bfe",
    "accent_glow": "#7c5ce730",
    "accent_dark": "#5a45b5",
    "text_primary": "#f0f0f5",
    "text_secondary": "#8888a8",
    "text_muted": "#555570",
    "online": "#2ed573",
    "idle": "#ffa502",
    "dnd": "#ff4757",
    "offline": "#555570",
    "bubble_self": "#7c5ce7",
    "bubble_other": "#1e1e34",
    "bubble_reply": "#262645",
    "bubble_self_text": "#ffffff",
    "bubble_other_text": "#f0f0f5",
}

FONTS = {
    "app_title": {"size": 18, "weight": "bold"},
    "h1": {"size": 16, "weight": "w600"},
    "h2": {"size": 15, "weight": "w600"},
    "body": {"size": 15, "weight": "normal"},
    "caption": {"size": 13, "weight": "normal"},
    "tiny": {"size": 11, "weight": "normal"},
    "badge": {"size": 11, "weight": "bold"},
    "tab": {"size": 13, "weight": "w500"},
}

ANIMATIONS = {
    "hover": {"duration": 150, "curve": "ease_out"},
    "active": {"duration": 100, "curve": "ease_in"},
    "slide": {"duration": 200, "curve": "ease_out"},
    "fade": {"duration": 200, "curve": "ease_in_out"},
    "badge_pop": {"duration": 200, "curve": "ease_out_back"},
    "send_bounce": {"duration": 100, "curve": "bounce_out"},
}

LAYOUT = {
    "sidebar_w": 320,
    "header_h": 64,
    "input_h": 64,
    "avatar_sz": 42,
    "badge_sz": 20,
    "bubble_max_width": 0.65,
    "bubble_radius_self": (16, 4, 16, 16),
    "bubble_radius_other": (4, 16, 16, 16),
    "input_radius": 22,
    "send_btn_sz": 40,
}




class ThemeEngine:
    def __init__(self):
        self.current = "dark"
        self.available_themes = ["dark", "light", "amoled", "nord", "telegram", "whatsapp"]
        self._custom = {}

    def set_theme(self, name):
        if name in self.available_themes or name in self._custom:
            self.current = name

    def get_colors(self):
        return {}

    def create_custom(self, name, base="dark", accent="#7c5ce7"):
        class CustomTheme:
            pass
        t = CustomTheme()
        t.name = name
        t.base = base
        t.accent = accent
        self._custom[name] = t
        self.available_themes.append(name)
        return t
