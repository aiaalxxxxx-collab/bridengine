""""Input Bar V2 — pill shape 44px, accent send button, attach/emoji."""
from engine.render.theme import COLORS, LAYOUT
import time

class InputBarRenderer:
    def __init__(self):
        self.cursor_blink = 0.0

    def render(self, renderer, font_mgr, draw, text, x, y, w):
        H = LAYOUT["input_h"]

        draw.fill_rect(renderer, x, y-1, w, 1, COLORS["bg_hover"])
        draw.fill_rect(renderer, x, y, w, H, COLORS["bg_main"])

        # Attach button
        draw.text(renderer, font_mgr, "📎", x+16, y+20, size=20, color=COLORS["text_secondary"])

        # Pill input
        pill_x = x + 48
        pill_w = w - 112
        draw.rounded_rect(renderer, pill_x, y+10, pill_w, 44, 
                         COLORS["bg_surface"], rad=LAYOUT["input_radius"])

        # Text or placeholder
        if text:
            draw.text(renderer, font_mgr, text, pill_x+20, y+22, 
                     size=15, color=COLORS["text_primary"])
        else:
            draw.text(renderer, font_mgr, "Message...", pill_x+20, y+22,
                     size=15, color=COLORS["text_muted"])

        # Cursor blink
        self.cursor_blink = (self.cursor_blink + 0.016) % 1.0
        if self.cursor_blink < 0.5 and True:  # focused
            cx = pill_x + 20 + draw.text_width(font_mgr, text, 15)
            draw.fill_rect(renderer, cx+2, y+20, 2, 22, COLORS["accent_light"])

        # Emoji button
        draw.text(renderer, font_mgr, "😊", x+w-80, y+20, size=20, color=COLORS["text_secondary"])

        # Send button (accent circle)
        sx = x + w - 52
        draw.circle(renderer, sx+16, y+32, LAYOUT["send_btn_sz"]//2, COLORS["accent"])
        draw.text(renderer, font_mgr, "▶", sx+10, y+22, size=16, color="#ffffff")
