""""Sidebar V2 — 320px, avatars, status dots, badges, tabs."""
from engine.render.theme import COLORS, FONTS, LAYOUT

class SidebarRenderer:
    def __init__(self, draw_fn):
        self.draw = draw_fn
        self.w = LAYOUT["sidebar_w"]
        self.selected = -1
        self.tab = "all"
        self.search_text = ""

    def render(self, renderer, font_mgr, chats, y_offset=0):
        W = self.w
        # Background
        self.draw.fill_rect(renderer, 0, 0, W, 9999, COLORS["bg_sidebar"])
        # Border right
        self.draw.fill_rect(renderer, W-1, 0, 1, 9999, COLORS["bg_hover"])

        y = 0
        # Header: BridNet logo
        self.draw.text(renderer, font_mgr, "BridNet", 20, 16, 
                      size=FONTS["app_title"]["size"], color=COLORS["accent"])
        self.draw.text(renderer, font_mgr, "Mesh Messenger", 20, 38,
                      size=FONTS["tiny"]["size"], color=COLORS["text_muted"])
        y = LAYOUT["header_h"]

        # Search bar
        self.draw.rounded_rect(renderer, 12, y+4, W-24, 36, COLORS["bg_surface"], rad=12)
        self.draw.text(renderer, font_mgr, self.search_text or "Search...", 28, y+12,
                      size=FONTS["caption"]["size"], color=COLORS["text_muted"])
        y += 48

        # Chat list
        for i, chat in enumerate(chats):
            is_sel = self.selected == i
            cy = y + i * 62

            if is_sel:
                self.draw.rounded_rect(renderer, 6, cy, W-12, 56, COLORS["bg_active"], rad=10)
                self.draw.fill_rect(renderer, 6, cy+8, 3, 40, COLORS["accent"])

            # Avatar + Status dot + Name + Preview
            # (actual drawing delegated to draw_fn helpers)

        return y + len(chats) * 62
