""""Empty State — logo, 3 status badges, E2E/Mesh ready."""
from engine.render.theme import COLORS

class EmptyStateRenderer:
    def render(self, renderer, font_mgr, draw, cx, cy):
        # Logo circle
        draw.circle(renderer, cx, cy-60, 32, COLORS["accent"])
        draw.text(renderer, font_mgr, "B", cx-10, cy-76, size=28, color="#ffffff")

        # Title
        draw.text(renderer, font_mgr, "BridNet", cx-40, cy-10, size=24, color=COLORS["text_primary"])
        draw.text(renderer, font_mgr, "Mesh Messenger", cx-65, cy+22, size=14, color=COLORS["text_muted"])

        # Action buttons
        draw.text(renderer, font_mgr, "Select a chat to start", cx-85, cy+50,
                 size=15, color=COLORS["text_secondary"])

        # Status badges
        badges = ["🔐 E2E encrypted", "📡 Mesh ready", "🌐 26 services"]
        for i, b in enumerate(badges):
            bx = cx - 60 + (i - 1) * 130
            draw.rounded_rect(renderer, bx, cy+80, 120, 32, COLORS["bg_surface"], rad=12)
            draw.text(renderer, font_mgr, b, bx+10, cy+88, size=12, color=COLORS["text_secondary"])
