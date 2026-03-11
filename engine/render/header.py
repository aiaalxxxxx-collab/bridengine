""""Chat Header V2 — 64px, avatar, transport badge, call icons."""
from engine.render.theme import COLORS, FONTS, LAYOUT

class HeaderRenderer:
    def render(self, renderer, font_mgr, draw, chat, x, w):
        H = LAYOUT["header_h"]
        draw.fill_rect(renderer, x, 0, w, H, COLORS["bg_main"])
        draw.fill_rect(renderer, x, H-1, w, 1, COLORS["bg_hover"])

        # Avatar
        draw.circle(renderer, x+28, 32, 18, chat.get("color", COLORS["accent"]))
        draw.text(renderer, font_mgr, chat.get("initial", "?"), x+20, 20, 
                 size=16, color="#ffffff")

        # Name + status
        draw.text(renderer, font_mgr, chat["name"], x+56, 14,
                 size=FONTS["h1"]["size"], color=COLORS["text_primary"])
        draw.text(renderer, font_mgr, 
                 f'{chat.get("status","offline")} • {chat.get("transport","TCP")}',
                 x+56, 36, size=FONTS["tiny"]["size"], color=COLORS["text_secondary"])

        # Call buttons
        draw.text(renderer, font_mgr, "📞", x+w-100, 20, size=20)
        draw.text(renderer, font_mgr, "📹", x+w-60, 20, size=20)
