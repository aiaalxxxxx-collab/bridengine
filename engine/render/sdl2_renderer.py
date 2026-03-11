"""BridEngine SDL2 Renderer — собственный UI без Flet.

Реальное SDL2 окно с:
- Text rendering через SDL2_ttf
- Input handling (keyboard, mouse)
- Chat UI layout (sidebar, bubbles, input bar)
- 60 FPS game loop

pip install PySDL2 pysdl2-dll
"""

import ctypes
import sys
import time
import os

try:
    import sdl2
    import sdl2.ext
    import sdl2.sdlttf as ttf
except ImportError:
    print("\033[91m❌ pip install PySDL2 pysdl2-dll\033[0m")
    sys.exit(1)


# ═══════════════════════════════════════════════════════════
# Color palette (GitHub Dark theme)
# ═══════════════════════════════════════════════════════════
class Colors:
    BG           = sdl2.SDL_Color(13, 17, 23, 255)
    SIDEBAR      = sdl2.SDL_Color(22, 27, 34, 255)
    BORDER       = sdl2.SDL_Color(33, 38, 45, 255)
    BUBBLE_IN    = sdl2.SDL_Color(33, 38, 45, 255)
    BUBBLE_OUT   = sdl2.SDL_Color(31, 111, 235, 255)
    INPUT_BG     = sdl2.SDL_Color(22, 27, 34, 255)
    TEXT_PRIMARY  = sdl2.SDL_Color(230, 237, 243, 255)
    TEXT_SECONDARY = sdl2.SDL_Color(125, 133, 144, 255)
    TEXT_CYAN     = sdl2.SDL_Color(88, 166, 255, 255)
    GREEN         = sdl2.SDL_Color(63, 185, 80, 255)
    YELLOW        = sdl2.SDL_Color(210, 153, 34, 255)
    CURSOR        = sdl2.SDL_Color(88, 166, 255, 255)


def color_to_uint32(c):
    """SDL_Color → uint32 for pixel manipulation."""
    return (c.a << 24) | (c.b << 16) | (c.g << 8) | c.r


# ═══════════════════════════════════════════════════════════
# Font manager
# ═══════════════════════════════════════════════════════════
class FontManager:
    def __init__(self):
        if ttf.TTF_Init() < 0:
            raise RuntimeError(f"TTF_Init failed: {ttf.TTF_GetError()}")
        self.fonts = {}
        self._find_system_font()

    def _find_system_font(self):
        """Find a usable system font."""
        candidates = []
        if sys.platform == "win32":
            windir = os.environ.get("WINDIR", "C:\\Windows")
            candidates = [
                os.path.join(windir, "Fonts", "segoeui.ttf"),
                os.path.join(windir, "Fonts", "consola.ttf"),
                os.path.join(windir, "Fonts", "arial.ttf"),
                os.path.join(windir, "Fonts", "tahoma.ttf"),
            ]
        else:
            candidates = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ]

        self.font_path = None
        for path in candidates:
            if os.path.exists(path):
                self.font_path = path
                break

        if not self.font_path:
            raise RuntimeError(f"No system font found! Tried: {candidates}")

    def get(self, size: int):
        if size not in self.fonts:
            font = ttf.TTF_OpenFont(self.font_path.encode(), size)
            if not font:
                raise RuntimeError(f"Failed to load font size {size}")
            self.fonts[size] = font
        return self.fonts[size]

    def close(self):
        for font in self.fonts.values():
            ttf.TTF_CloseFont(font)
        ttf.TTF_Quit()


# ═══════════════════════════════════════════════════════════
# Text rendering
# ═══════════════════════════════════════════════════════════
def render_text(renderer, font_mgr, text, x, y, size=14, color=None):
    """Render UTF-8 text to SDL2 renderer. Returns (w, h)."""
    if not text:
        return (0, 0)
    color = color or Colors.TEXT_PRIMARY
    font = font_mgr.get(size)
    surface = ttf.TTF_RenderUTF8_Blended(font, text.encode("utf-8"), color)
    if not surface:
        return (0, 0)
    texture = sdl2.SDL_CreateTextureFromSurface(renderer, surface)
    w, h = surface.contents.w, surface.contents.h
    dst = sdl2.SDL_Rect(x, y, w, h)
    sdl2.SDL_RenderCopy(renderer, texture, None, dst)
    sdl2.SDL_DestroyTexture(texture)
    sdl2.SDL_FreeSurface(surface)
    return (w, h)


def draw_rect(renderer, x, y, w, h, color):
    """Draw filled rectangle."""
    sdl2.SDL_SetRenderDrawColor(renderer, color.r, color.g, color.b, color.a)
    rect = sdl2.SDL_Rect(x, y, w, h)
    sdl2.SDL_RenderFillRect(renderer, rect)


def draw_rounded_rect(renderer, x, y, w, h, color, radius=8):
    """Draw rounded rectangle (approximate with overlapping rects)."""
    sdl2.SDL_SetRenderDrawColor(renderer, color.r, color.g, color.b, color.a)
    # Main body
    sdl2.SDL_RenderFillRect(renderer, sdl2.SDL_Rect(x + radius, y, w - 2 * radius, h))
    # Left/right columns
    sdl2.SDL_RenderFillRect(renderer, sdl2.SDL_Rect(x, y + radius, w, h - 2 * radius))
    # Corners (filled circles approximation)
    corners = [
        (x + radius, y + radius),
        (x + w - radius, y + radius),
        (x + radius, y + h - radius),
        (x + w - radius, y + h - radius),
    ]
    for cx, cy in corners:
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx * dx + dy * dy <= radius * radius:
                    sdl2.SDL_RenderDrawPoint(renderer, cx + dx, cy + dy)


# ═══════════════════════════════════════════════════════════
# Chat data
# ═══════════════════════════════════════════════════════════
class ChatState:
    def __init__(self):
        self.chats = [
            {"name": "Alice", "emoji": "🔐", "status": "online", "last": "Mesh works!"},
            {"name": "Bob", "emoji": "📡", "status": "idle", "last": "DHT sync OK"},
            {"name": "Devs", "emoji": "💻", "status": "online", "last": "CI passed"},
            {"name": "Urui AI", "emoji": "🤖", "status": "online", "last": "How can I help?"},
        ]
        self.selected = -1
        self.messages = {}  # chat_idx -> [(text, outgoing)]
        self.input_text = ""
        self.cursor_visible = True
        self.cursor_timer = 0.0

        # Seed messages
        for i in range(len(self.chats)):
            self.messages[i] = [(self.chats[i]["last"], False)]

        self.responses = [
            ["Hey!", "Mesh is stable", "E2E works", "Send via LoRa!"],
            ["Ping 5ms!", "12 peers online", "DHT OK", "WiFi Direct active"],
            ["PR merged!", "v2.1 soon", "500+ tests", "New module ready"],
            ["I'll help!", "Signal Protocol", "BridEngine", "Use /mesh"],
        ]

    def send(self):
        if not self.input_text.strip() or self.selected < 0:
            return
        self.messages[self.selected].append((self.input_text, True))
        # Auto-reply
        import random
        reply = random.choice(self.responses[self.selected])
        self.messages[self.selected].append((reply, False))
        self.input_text = ""


# ═══════════════════════════════════════════════════════════
# Main render loop
# ═══════════════════════════════════════════════════════════
SIDEBAR_W = 260
HEADER_H = 52
INPUT_H = 52
WIN_W, WIN_H = 1280, 720


def run_sdl2_messenger():
    """Launch BridEngine SDL2 messenger — zero Flet dependency."""
    sdl2.ext.init()
    if ttf.TTF_Init() < 0:
        print(f"TTF_Init failed: {ttf.TTF_GetError()}")
        return

    window = sdl2.SDL_CreateWindow(
        b"BridNet v2.0 \xe2\x80\x94 BridEngine SDL2",
        sdl2.SDL_WINDOWPOS_CENTERED, sdl2.SDL_WINDOWPOS_CENTERED,
        WIN_W, WIN_H,
        sdl2.SDL_WINDOW_SHOWN | sdl2.SDL_WINDOW_RESIZABLE,
    )
    renderer = sdl2.SDL_CreateRenderer(window, -1,
        sdl2.SDL_RENDERER_ACCELERATED | sdl2.SDL_RENDERER_PRESENTVSYNC)

    font_mgr = FontManager()
    state = ChatState()
    sdl2.SDL_StartTextInput()

    running = True
    frame = 0
    t0 = time.time()

    while running:
        dt = time.time()
        event = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(event):
            if event.type == sdl2.SDL_QUIT:
                running = False

            elif event.type == sdl2.SDL_KEYDOWN:
                sym = event.key.keysym.sym
                if sym == sdl2.SDLK_ESCAPE:
                    running = False
                elif sym == sdl2.SDLK_RETURN:
                    state.send()
                elif sym == sdl2.SDLK_BACKSPACE:
                    state.input_text = state.input_text[:-1]
                elif sym == sdl2.SDLK_TAB:
                    # Cycle chats
                    state.selected = (state.selected + 1) % len(state.chats)

            elif event.type == sdl2.SDL_TEXTINPUT:
                text = event.text.text.decode("utf-8", errors="replace")
                state.input_text += text

            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN:
                mx = event.button.x
                my = event.button.y
                # Click on sidebar chat items
                if mx < SIDEBAR_W:
                    chat_y_start = HEADER_H + 44  # after search bar
                    idx = (my - chat_y_start) // 56
                    if 0 <= idx < len(state.chats):
                        state.selected = idx

        # Get current window size
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetWindowSize(window, ww, wh)
        win_w, win_h = ww.value, wh.value

        # ── Clear ──
        c = Colors.BG
        sdl2.SDL_SetRenderDrawColor(renderer, c.r, c.g, c.b, 255)
        sdl2.SDL_RenderClear(renderer)

        # ── Sidebar ──
        draw_rect(renderer, 0, 0, SIDEBAR_W, win_h, Colors.SIDEBAR)
        # Sidebar border
        draw_rect(renderer, SIDEBAR_W - 1, 0, 1, win_h, Colors.BORDER)

        # Title
        render_text(renderer, font_mgr, "BridNet", 16, 14, size=20, color=Colors.TEXT_CYAN)

        # Search bar
        draw_rounded_rect(renderer, 12, HEADER_H, SIDEBAR_W - 24, 32, Colors.BG, radius=6)
        render_text(renderer, font_mgr, "Search...", 22, HEADER_H + 7, size=13, color=Colors.TEXT_SECONDARY)

        # Chat list
        cy = HEADER_H + 44
        for i, chat in enumerate(state.chats):
            is_sel = state.selected == i
            if is_sel:
                draw_rounded_rect(renderer, 6, cy, SIDEBAR_W - 12, 50, Colors.BG, radius=6)

            # Status dot
            dot_color = Colors.GREEN if chat["status"] == "online" else Colors.YELLOW
            cx_dot, cy_dot = 18, cy + 18
            for dx in range(-4, 5):
                for dy in range(-4, 5):
                    if dx*dx + dy*dy <= 16:
                        sdl2.SDL_SetRenderDrawColor(renderer, dot_color.r, dot_color.g, dot_color.b, 255)
                        sdl2.SDL_RenderDrawPoint(renderer, cx_dot + dx, cy_dot + dy)

            # Name + last message
            render_text(renderer, font_mgr, f"{chat['name']} {chat['emoji']}", 30, cy + 6, size=14)
            render_text(renderer, font_mgr, chat["last"][:28], 30, cy + 26, size=12, color=Colors.TEXT_SECONDARY)
            cy += 56

        # Mesh status
        render_text(renderer, font_mgr, "Mesh: 26 services", 16, win_h - 28, size=11, color=Colors.GREEN)

        # ── Chat area ──
        chat_x = SIDEBAR_W
        chat_w = win_w - SIDEBAR_W

        if state.selected >= 0:
            chat = state.chats[state.selected]

            # Header
            draw_rect(renderer, chat_x, 0, chat_w, HEADER_H, Colors.BG)
            draw_rect(renderer, chat_x, HEADER_H - 1, chat_w, 1, Colors.BORDER)
            render_text(renderer, font_mgr, f"{chat['name']} {chat['emoji']}", chat_x + 16, 14, size=18)

            # Messages
            msg_y = HEADER_H + 12
            msgs = state.messages.get(state.selected, [])
            for text, outgoing in msgs:
                bubble_color = Colors.BUBBLE_OUT if outgoing else Colors.BUBBLE_IN
                # Measure text
                font = font_mgr.get(14)
                tw, th = ctypes.c_int(0), ctypes.c_int(0)
                ttf.TTF_SizeUTF8(font, text.encode("utf-8"), tw, th)
                bw = min(tw.value + 24, chat_w - 80)
                bh = th.value + 16

                if outgoing:
                    bx = chat_x + chat_w - bw - 16
                else:
                    bx = chat_x + 16

                draw_rounded_rect(renderer, bx, msg_y, bw, bh, bubble_color, radius=10)
                render_text(renderer, font_mgr, text, bx + 12, msg_y + 8, size=14)
                msg_y += bh + 8

            # Input bar
            input_y = win_h - INPUT_H
            draw_rect(renderer, chat_x, input_y - 1, chat_w, 1, Colors.BORDER)
            draw_rect(renderer, chat_x, input_y, chat_w, INPUT_H, Colors.BG)
            draw_rounded_rect(renderer, chat_x + 12, input_y + 8, chat_w - 80, 36, Colors.INPUT_BG, radius=18)

            # Input text + cursor
            display_text = state.input_text if state.input_text else ""
            if display_text:
                render_text(renderer, font_mgr, display_text, chat_x + 24, input_y + 16, size=14)
            else:
                render_text(renderer, font_mgr, "Message...", chat_x + 24, input_y + 16, size=14, color=Colors.TEXT_SECONDARY)

            # Blinking cursor
            state.cursor_timer += 0.016
            if state.cursor_timer > 1.0:
                state.cursor_timer = 0.0
            if state.cursor_timer < 0.5:
                # Calculate cursor x position
                if display_text:
                    cw = ctypes.c_int(0)
                    ch = ctypes.c_int(0)
                    ttf.TTF_SizeUTF8(font_mgr.get(14), display_text.encode("utf-8"), cw, ch)
                    cursor_x = chat_x + 24 + cw.value + 2
                else:
                    cursor_x = chat_x + 24
                draw_rect(renderer, cursor_x, input_y + 16, 2, 18, Colors.CURSOR)

            # Send button
            send_x = chat_x + chat_w - 56
            render_text(renderer, font_mgr, ">>", send_x, input_y + 16, size=16, color=Colors.TEXT_CYAN)

        else:
            # No chat selected
            render_text(renderer, font_mgr, "Select a chat", chat_x + chat_w // 2 - 60, win_h // 2 - 10,
                       size=18, color=Colors.TEXT_SECONDARY)

        # ── FPS counter ──
        frame += 1
        elapsed = time.time() - t0
        if elapsed > 0:
            fps = frame / elapsed
            render_text(renderer, font_mgr, f"{fps:.0f} fps", win_w - 70, 6, size=11, color=Colors.TEXT_SECONDARY)

        sdl2.SDL_RenderPresent(renderer)

    # Cleanup
    font_mgr.close()
    sdl2.SDL_StopTextInput()
    sdl2.SDL_DestroyRenderer(renderer)
    sdl2.SDL_DestroyWindow(window)
    sdl2.ext.quit()

    elapsed = time.time() - t0
    fps = frame / elapsed if elapsed > 0 else 0
    print(f"\033[92m\u2705 SDL2 closed. {frame} frames, {elapsed:.1f}s, {fps:.0f} fps\033[0m")


if __name__ == "__main__":
    run_sdl2_messenger()
