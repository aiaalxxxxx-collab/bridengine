"""BridEngine Chat Header — name, status, actions, back."""
from engine.render.sdl2_backend import SDL2Backend, Color

class ChatHeader:
    def __init__(self):
        self.name = "Chat"
        self.status = "online"
        self.avatar_letter = "?"
        self.is_group = False
        self.members_count = 0
        self.typing_users = []
        self.muted = False
        self.pinned = False

    def paint(self, r: SDL2Backend, x: int, y: int, w: int):
        h = 56
        r.draw_rect(x, y, w, h, color=Color.from_hex("0d0d15"))
        r.draw_rect(x, y + h - 1, w, 1, color=Color.from_hex("1e1e34"))

        # Back button
        r.draw_text("←", x + 12, y + 16, color=Color.from_hex("7c5ce7"), font_size=20)

        # Avatar
        r.draw_circle(x + 52, y + 28, 18, color=Color.from_hex("2d2d44"))
        r.draw_text(self.avatar_letter, x + 44, y + 16,
                    color=Color.from_hex("f0f0f5"), font_size=18)
        if self.status == "online":
            r.draw_circle(x + 64, y + 40, 5, color=Color.from_hex("2ed573"))

        # Name
        r.draw_text(self.name, x + 78, y + 8,
                    color=Color.from_hex("f0f0f5"), font_size=16)

        # Status / typing
        if self.typing_users:
            names = ", ".join(self.typing_users[:2])
            status_text = f"{names} typing..."
            sc = "7c5ce7"
        elif self.is_group:
            status_text = f"{self.members_count} members"
            sc = "555570"
        else:
            status_text = self.status
            sc = "2ed573" if self.status == "online" else "555570"
        r.draw_text(status_text, x + 78, y + 32, color=Color.from_hex(sc), font_size=12)

        # Action icons
        icons = ["📞", "🔍", "⋮"]
        ix = w - 40
        for icon in reversed(icons):
            r.draw_text(icon, x + ix, y + 16, color=Color.from_hex("8888a8"), font_size=18)
            ix -= 40

        # Badges
        if self.muted:
            r.draw_text("🔇", x + 78 + len(self.name) * 9, y + 8,
                        color=Color.from_hex("555570"), font_size=12)
