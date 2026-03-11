""""Message Bubbles V2 — self/other/reply, max-width 65%, shadow."""
from engine.render.theme import COLORS, LAYOUT

class BubbleRenderer:
    def render_message(self, renderer, font_mgr, draw, msg, x, y, chat_w):
        text, outgoing, ts = msg["text"], msg["outgoing"], msg.get("ts", "")
        reply = msg.get("reply")
        max_w = int(chat_w * LAYOUT["bubble_max_width"])

        # Measure text
        tw = draw.text_width(font_mgr, text, 15)
        bw = min(tw + 28, max_w)
        bh = 38

        if reply:
            bh += 30  # reply preview height

        color = COLORS["bubble_self"] if outgoing else COLORS["bubble_other"]
        text_c = COLORS["bubble_self_text"] if outgoing else COLORS["bubble_other_text"]

        if outgoing:
            bx = x + chat_w - bw - 20
            rad = LAYOUT["bubble_radius_self"]
        else:
            bx = x + 20
            rad = LAYOUT["bubble_radius_other"]

        # Shadow
        draw.rounded_rect(renderer, bx+2, y+2, bw, bh, "#00000020", rad=14)
        # Bubble
        draw.rounded_rect(renderer, bx, y, bw, bh, color, rad=14)

        # Reply preview
        ry = y + 8
        if reply:
            draw.rounded_rect(renderer, bx+10, ry, bw-20, 24, COLORS["bubble_reply"], rad=8)
            draw.fill_rect(renderer, bx+10, ry, 3, 24, COLORS["accent"])
            draw.text(renderer, font_mgr, reply[:30], bx+18, ry+5,
                     size=12, color=COLORS["text_secondary"])
            ry += 30

        # Message text
        draw.text(renderer, font_mgr, text, bx+14, ry, size=15, color=text_c)

        # Timestamp
        draw.text(renderer, font_mgr, ts, bx+bw-42, y+bh-16,
                 size=11, color=COLORS["text_muted"])

        return bh + 8
