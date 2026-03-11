"""BridEngine Chat Bubbles — message rendering, reply, forward, read."""
from engine.render.sdl2_backend import SDL2Backend, Color
import time, math

class MessageBubble:
    def __init__(self, text, outgoing=True, **kw):
        self.text = text
        self.outgoing = outgoing
        self.time_str = kw.get("time", "")
        self.read = kw.get("read", False)
        self.reply_to = kw.get("reply_to", "")
        self.reply_name = kw.get("reply_name", "")
        self.forwarded = kw.get("forwarded", False)
        self.edited = kw.get("edited", False)
        self.reactions = kw.get("reactions", {})
        self.selected = False

    def height(self, max_w: int = 300) -> int:
        lines = max(1, len(self.text) * 9 // max_w + 1)
        h = lines * 20 + 32
        if self.reply_to:
            h += 36
        if self.forwarded:
            h += 20
        if self.reactions:
            h += 24
        return h

class BubbleRenderer:
    @staticmethod
    def paint(r: SDL2Backend, msg: MessageBubble, x: int, y: int, area_w: int):
        max_bw = min(int(area_w * 0.7), 400)
        text_w = min(len(msg.text) * 9, max_bw - 24)
        bw = text_w + 24
        bh = msg.height(max_bw)

        if msg.outgoing:
            bx = x + area_w - bw - 12
            bg = "1a1a3e"
            border = "7c5ce740"
        else:
            bx = x + 12
            bg = "1e1e34"
            border = "2d2d44"

        if msg.selected:
            r.draw_rect(x, y, area_w, bh + 4, color=Color.from_hex("7c5ce710"))

        r.draw_rect(bx, y, bw, bh, color=Color.from_hex(bg), corner_radius=16)

        ty = y + 8

        if msg.forwarded:
            r.draw_text("↗ Forwarded", bx + 12, ty,
                        color=Color.from_hex("7c5ce7"), font_size=11)
            ty += 20

        if msg.reply_to:
            r.draw_rect(bx + 10, ty, 3, 28, color=Color.from_hex("7c5ce7"))
            r.draw_text(msg.reply_name, bx + 18, ty,
                        color=Color.from_hex("7c5ce7"), font_size=11)
            r.draw_text(msg.reply_to[:30], bx + 18, ty + 14,
                        color=Color.from_hex("555570"), font_size=11)
            ty += 36

        r.draw_text(msg.text, bx + 12, ty,
                    color=Color.from_hex("f0f0f5"), font_size=14)

        # Time + status
        status = ""
        if msg.outgoing:
            status = " ✓✓" if msg.read else " ✓"
        edited = " edited" if msg.edited else ""
        meta = f"{msg.time_str}{edited}{status}"
        r.draw_text(meta, bx + bw - len(meta) * 6 - 8, y + bh - 18,
                    color=Color.from_hex("555570"), font_size=10)

        # Reactions
        if msg.reactions:
            rx = bx + 8
            ry = y + bh - 22
            for emoji, count in msg.reactions.items():
                rw = len(emoji) * 10 + 24
                r.draw_rect(rx, ry, rw, 20,
                            color=Color.from_hex("12121e"), corner_radius=10)
                r.draw_text(f"{emoji} {count}", rx + 6, ry + 3,
                            color=Color.from_hex("f0f0f5"), font_size=11)
                rx += rw + 4
