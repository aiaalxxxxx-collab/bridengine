"""BridEngine Chat Input — text, attach, emoji, voice, send."""
from engine.render.sdl2_backend import SDL2Backend, Color
import time, math

class ChatInput:
    def __init__(self):
        self.text = ""
        self.cursor = 0
        self.reply_to = ""
        self.reply_name = ""
        self.editing_mid = None
        self.recording_voice = False
        self.record_start = 0

    def on_key(self, sym, mod, send_fn=None):
        import sdl2
        if sym == sdl2.SDLK_RETURN and not (mod & sdl2.KMOD_SHIFT):
            if self.text.strip() and send_fn:
                send_fn(self.text, reply_to=self.reply_to, edit_mid=self.editing_mid)
            self.text = ""
            self.cursor = 0
            self.reply_to = ""
            self.editing_mid = None
        elif sym == sdl2.SDLK_BACKSPACE:
            if self.cursor > 0:
                self.text = self.text[:self.cursor-1] + self.text[self.cursor:]
                self.cursor -= 1
        elif sym == sdl2.SDLK_LEFT:
            self.cursor = max(0, self.cursor - 1)
        elif sym == sdl2.SDLK_RIGHT:
            self.cursor = min(len(self.text), self.cursor + 1)
        elif sym == sdl2.SDLK_ESCAPE:
            self.reply_to = ""
            self.editing_mid = None

    def on_text(self, text: str):
        self.text = self.text[:self.cursor] + text + self.text[self.cursor:]
        self.cursor += len(text)

    def paint(self, r: SDL2Backend, x: int, y: int, w: int):
        h = 56
        if self.reply_to or self.editing_mid:
            h += 36

        r.draw_rect(x, y - h, w, h, color=Color.from_hex("0d0d15"))
        r.draw_rect(x, y - h, w, 1, color=Color.from_hex("1e1e34"))

        ty = y - h + 8

        if self.reply_to:
            r.draw_rect(x + 12, ty, w - 24, 28, color=Color.from_hex("1e1e34"), corner_radius=8)
            r.draw_rect(x + 14, ty + 4, 3, 20, color=Color.from_hex("7c5ce7"))
            r.draw_text(f"↩ {self.reply_name}", x + 22, ty + 2,
                        color=Color.from_hex("7c5ce7"), font_size=11)
            r.draw_text(self.reply_to[:40], x + 22, ty + 14,
                        color=Color.from_hex("555570"), font_size=11)
            r.draw_text("✕", x + w - 32, ty + 6, color=Color.from_hex("555570"), font_size=14)
            ty += 36
        elif self.editing_mid:
            r.draw_rect(x + 12, ty, w - 24, 28, color=Color.from_hex("1e1e34"), corner_radius=8)
            r.draw_text("✏ Editing", x + 22, ty + 6,
                        color=Color.from_hex("ffa502"), font_size=12)
            ty += 36

        # Attach button
        r.draw_text("📎", x + 14, ty + 10, font_size=20)

        # Text field
        fx = x + 48
        fw = w - 120
        r.draw_rect(fx, ty + 4, fw, 36, color=Color.from_hex("12121e"), corner_radius=18)

        display = self.text or "Message…"
        tc = "f0f0f5" if self.text else "555570"
        r.draw_text(display[:50], fx + 14, ty + 12, color=Color.from_hex(tc), font_size=14)

        # Cursor blink
        if self.text and int(time.time() * 2) % 2:
            cx = fx + 14 + self.cursor * 8
            r.draw_rect(cx, ty + 10, 2, 20, color=Color.from_hex("7c5ce7"))

        # Emoji button
        r.draw_text("😊", x + w - 68, ty + 10, font_size=18)

        # Send / Voice
        if self.text.strip():
            r.draw_circle(x + w - 30, ty + 22, 18, color=Color.from_hex("7c5ce7"))
            r.draw_text("➤", x + w - 38, ty + 12, color=Color.from_hex("f0f0f5"), font_size=18)
        else:
            r.draw_text("🎤", x + w - 38, ty + 10, font_size=20)
            if self.recording_voice:
                dur = time.time() - self.record_start
                r.draw_rect(fx, ty + 4, fw, 36, color=Color.from_hex("f8514920"), corner_radius=18)
                r.draw_text(f"🔴 {dur:.1f}s — slide to cancel", fx + 14, ty + 12,
                            color=Color.from_hex("f85149"), font_size=14)
