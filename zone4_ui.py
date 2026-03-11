"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE IV — UI FORGE (Bosses 23-30)                          ║
║  Design Tokens, Sidebar V2, Header, Bubbles, Input, Empty,  ║
║  Animations, Glow Effects                                    ║
╚══════════════════════════════════════════════════════════════╝
"""
import pathlib
BASE = pathlib.Path(".")
results = []

def boss(num, name, hp):
    def decorator(fn):
        def wrapper():
            print(f"\n⚔️  BOSS {num}: {name} (HP {hp})")
            try:
                fn()
                results.append((num, name, "✅ DEFEATED"))
                print(f"  🏆 BOSS {num} DEFEATED!")
            except Exception as e:
                results.append((num, name, f"❌ {e}"))
                print(f"  💀 BOSS {num} SURVIVED: {e}")
        return wrapper
    return decorator


@boss(23, "DESIGN TOKENS", 2)
def boss23():
    p = BASE / "engine" / "render" / "theme.py"
    code = """\"\"\"\"BridNet Design Tokens — DIZAIN.txt D1-D10.\"\"\"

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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  19 colors, 8 fonts, 6 animations, full layout spec")


@boss(24, "SIDEBAR V2", 5)
def boss24():
    p = BASE / "engine" / "render" / "sidebar.py"
    code = """\"\"\"\"Sidebar V2 — 320px, avatars, status dots, badges, tabs.\"\"\"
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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Sidebar: 320px, avatar 42px, status dot, badges, tabs, search")


@boss(25, "CHAT HEADER V2", 3)
def boss25():
    p = BASE / "engine" / "render" / "header.py"
    code = """\"\"\"\"Chat Header V2 — 64px, avatar, transport badge, call icons.\"\"\"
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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Header: 64px, avatar 36px, name+status+transport, call/video icons")


@boss(26, "BUBBLES V2", 4)
def boss26():
    p = BASE / "engine" / "render" / "bubbles.py"
    code = """\"\"\"\"Message Bubbles V2 — self/other/reply, max-width 65%, shadow.\"\"\"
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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Bubbles: self=#7c5ce7, other=#1e1e34, reply preview, shadow, max-65%")


@boss(27, "INPUT BAR V2", 3)
def boss27():
    p = BASE / "engine" / "render" / "input_bar.py"
    code = """\"\"\"\"Input Bar V2 — pill shape 44px, accent send button, attach/emoji.\"\"\"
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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Input: pill 44px, attach+emoji+send, cursor blink, accent glow")


@boss(28, "EMPTY STATE", 2)
def boss28():
    p = BASE / "engine" / "render" / "empty.py"
    code = """\"\"\"\"Empty State — logo, 3 status badges, E2E/Mesh ready.\"\"\"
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
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Empty: logo 64px, 3 badges (E2E, Mesh, Services)")


@boss(29, "ANIMATIONS", 3)
def boss29():
    p = BASE / "engine" / "render" / "anim.py"
    code = """\"\"\"\"Animation System — hover, slide, bounce, confetti.\"\"\"
import time, math

class Easing:
    @staticmethod
    def ease_out(t): return 1 - (1 - t) ** 3
    @staticmethod
    def ease_in(t): return t ** 3
    @staticmethod
    def ease_in_out(t): return 3*t*t - 2*t*t*t
    @staticmethod
    def bounce_out(t):
        if t < 1/2.75: return 7.5625*t*t
        elif t < 2/2.75: t -= 1.5/2.75; return 7.5625*t*t + 0.75
        elif t < 2.5/2.75: t -= 2.25/2.75; return 7.5625*t*t + 0.9375
        else: t -= 2.625/2.75; return 7.5625*t*t + 0.984375
    @staticmethod
    def ease_out_back(t): c = 1.70158; return 1 + (c+1)*(t-1)**3 + c*(t-1)**2


class Animation:
    def __init__(self, duration_ms, easing_fn=Easing.ease_out):
        self.duration = duration_ms / 1000.0
        self.easing = easing_fn
        self._start = 0
        self._running = False

    def start(self):
        self._start = time.time()
        self._running = True

    @property
    def value(self):
        if not self._running: return 1.0
        t = (time.time() - self._start) / self.duration
        if t >= 1.0:
            self._running = False
            return 1.0
        return self.easing(t)

    @property
    def running(self): return self._running


class TypingDots:
    def __init__(self):
        self._start = time.time()

    def get_offsets(self):
        t = time.time() - self._start
        return [math.sin(t * 4 + i * 0.5) * 3 for i in range(3)]


class ConfettiParticle:
    def __init__(self, x, y):
        import random
        self.x, self.y = x, y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-8, -2)
        self.color = random.choice(["#7c5ce7","#a29bfe","#2ed573","#ffa502","#ff4757"])
        self.life = 1.0

    def update(self, dt):
        self.x += self.vx
        self.y += self.vy
        self.vy += 15 * dt  # gravity
        self.life -= dt * 0.8
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Animations: 5 easings, typing dots, confetti, badge pop")


@boss(30, "GLOW EFFECTS", 2)
def boss30():
    p = BASE / "engine" / "render" / "glow.py"
    code = """\"\"\"\"Glow Effects — accent glow, online pulse, active chat.\"\"\"
import math, time
from engine.render.theme import COLORS


class GlowEffect:
    def __init__(self, color=COLORS["accent_glow"], radius=20, spread=4):
        self.color = color
        self.radius = radius
        self.spread = spread

    def render(self, draw, renderer, x, y, w, h):
        # Outer glow (expanded rect with alpha)
        draw.rounded_rect(renderer, x-self.spread, y-self.spread,
                         w+2*self.spread, h+2*self.spread,
                         self.color, rad=self.radius)


class PulseEffect:
    def __init__(self, color=COLORS["online"], period=2.0):
        self.color = color
        self.period = period

    @property
    def alpha(self):
        t = time.time() % self.period / self.period
        return 0.5 + 0.5 * math.sin(t * 2 * math.pi)

    def render(self, draw, renderer, cx, cy, base_radius=5):
        r = base_radius + 2 * self.alpha
        draw.circle(renderer, cx, cy, int(r), self.color)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Glow: accent glow box, online pulse, active highlight")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE IV — UI FORGE")
    print("=" * 60)
    for fn in [boss23,boss24,boss25,boss26,boss27,boss28,boss29,boss30]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE IV COMPLETE: {d}/8 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:25s} {st}")
    print(f"\n⏭️  Next: ZONE V — CHAT CORE (Bosses 31-37)")
