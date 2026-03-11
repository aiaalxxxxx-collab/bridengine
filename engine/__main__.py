"""BridEngine entry point.

Usage:
    python -m bridengine                     # BridNet messenger (Flet)
    python -m bridengine --mode browser      # BridBrowser (Flet)
    python -m bridengine --mode both         # Both
    python -m bridengine --sdl2              # SDL2 window test
    python -m bridengine --tcp-chat          # TCP chat demo (two terminals)
    python -m bridengine --dev               # Dev mode
    python -m bridengine --info              # Show engine info
"""

import sys
import argparse
import logging

# ═══════════════════════════════════════════════════════════
# Logging setup
# ═══════════════════════════════════════════════════════════
def setup_logging(dev: bool = False):
    handler = logging.StreamHandler()
    fmt = logging.Formatter(
        "\033[90m%(asctime)s\033[0m \033[96m[%(name)s]\033[0m %(message)s",
        datefmt="%H:%M:%S"
    )
    handler.setFormatter(fmt)
    root = logging.getLogger("BridEngine")
    root.addHandler(handler)
    root.setLevel(logging.DEBUG if dev else logging.INFO)
    return root


BANNER = """\033[96m
 ██████╗ ██████╗ ██╗██████╗ ███████╗███╗   ██╗ ██████╗ ██╗███╗   ██╗███████╗
 ██╔══██╗██╔══██╗██║██╔══██╗██╔════╝████╗  ██║██╔════╝ ██║████╗  ██║██╔════╝
 ██████╔╝██████╔╝██║██║  ██║█████╗  ██╔██╗ ██║██║  ███╗██║██╔██╗ ██║█████╗  
 ██╔══██╗██╔══██╗██║██║  ██║██╔══╝  ██║╚██╗██║██║   ██║██║██║╚██╗██║██╔══╝  
 ██████╔╝██║  ██║██║██████╔╝███████╗██║ ╚████║╚██████╔╝██║██║ ╚████║███████╗
 ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝ ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝╚══════╝
\033[0m\033[90m  v1.0.0 • Mesh Engine for Messengers & Browsers\033[0m
"""


# ═══════════════════════════════════════════════════════════
# Boot engine modules
# ═══════════════════════════════════════════════════════════
def boot_engine(dev: bool = False):
    """Load and start all engine modules."""
    from engine.kernel.wiring import ModuleManager
    mgr = ModuleManager()
    mgr.register_all()
    mgr.init_all()
    mgr.start_all()
    return mgr


# ═══════════════════════════════════════════════════════════
# MODE: Flet Messenger / Browser
# ═══════════════════════════════════════════════════════════
def run_flet(mode: str, mgr):
    """Launch BridNet/BridBrowser via Flet."""
    try:
        import flet as ft
    except ImportError:
        print("\033[91m❌ Flet не установлен! Запусти: pip install flet\033[0m")
        sys.exit(1)

    import random, time as _time

    def flet_main(page: ft.Page):
        page.title = "BridNet v2.0 — Powered by BridEngine"
        page.theme_mode = ft.ThemeMode.DARK
        page.window.width = 920
        page.window.height = 660
        page.padding = 0
        page.bgcolor = "#0d1117"

        chats_data = [
            ("Alice 🔐", "Mesh работает!", "🟢"),
            ("Bob 📡", "DHT sync OK", "🟡"),
            ("Devs 💻", "CI passed ✅", "🔵"),
            ("Urui 🤖", "Чем помогу?", "🟢"),
        ]
        responses = [
            ["Привет!", "Mesh стабилен 🟢", "E2E работает ✅", "Отправь через LoRa!"],
            ["Пинг 5ms!", "12 peers online", "DHT OK 📡", "WiFi Direct активен"],
            ["PR merged!", "v2.1 скоро 🚀", "500+ тестов ✅", "Новый модуль готов"],
            ["Помогу с кодом!", "Signal Protocol 🔐", "BridEngine — mesh движок", "Используй /mesh"],
        ]

        sel = {"idx": None}
        msgs_view = ft.ListView(spacing=8, expand=True, auto_scroll=True)
        inp = ft.TextField(hint_text="Сообщение...", border_radius=25, filled=True,
                          expand=True, height=44, border_color=ft.Colors.TRANSPARENT,
                          focused_border_color=ft.Colors.CYAN_700)
        header = ft.Text("Выбери чат", size=18, weight=ft.FontWeight.BOLD)
        chat_list = ft.ListView(spacing=2, expand=True)

        def bubble(text, outgoing=False):
            return ft.Row([
                ft.Container(expand=True) if outgoing else ft.Container(width=0),
                ft.Container(
                    content=ft.Text(text, size=14, color=ft.Colors.WHITE),
                    bgcolor="#1f6feb" if outgoing else "#21262d",
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    border_radius=ft.BorderRadius.only(14, 14, 0 if outgoing else 14, 14 if outgoing else 0),
                    margin=ft.Margin.only(left=60 if outgoing else 0, right=0 if outgoing else 60),
                ),
                ft.Container(width=0) if outgoing else ft.Container(expand=True),
            ] if not outgoing else [
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(text, size=14, color=ft.Colors.WHITE),
                    bgcolor="#1f6feb",
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    border_radius=ft.BorderRadius.only(14, 14, 0, 14),
                    margin=ft.Margin.only(left=60),
                ),
            ])

        def select(i):
            sel["idx"] = i
            header.value = chats_data[i][0]
            msgs_view.controls.clear()
            msgs_view.controls.append(bubble(chats_data[i][1]))
            refresh_sidebar()
            page.update()

        def send(e=None):
            t = inp.value.strip()
            if not t or sel["idx"] is None: return
            msgs_view.controls.append(bubble(t, outgoing=True))
            inp.value = ""
            page.update()
            _time.sleep(0.25)
            r = random.choice(responses[sel["idx"]])
            msgs_view.controls.append(bubble(r))
            page.update()

        inp.on_submit = send

        def refresh_sidebar():
            chat_list.controls.clear()
            for i, (name, last, dot) in enumerate(chats_data):
                is_sel = sel["idx"] == i
                chat_list.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Text(dot, size=10),
                            ft.Column([
                                ft.Text(name, size=14, weight=ft.FontWeight.W_600),
                                ft.Text(last, size=11, color=ft.Colors.WHITE54),
                            ], spacing=1, expand=True),
                        ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                        border_radius=10,
                        bgcolor="#1c2333" if is_sel else None,
                        on_click=lambda e, idx=i: select(idx), ink=True,
                    )
                )

        refresh_sidebar()

        # Mesh status bar
        svc = mgr.ctx.service_count
        mesh_bar = ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.CELL_TOWER, color=ft.Colors.GREEN_400, size=14),
                ft.Text(f"Mesh: {svc} services", size=11, color=ft.Colors.GREEN_400),
            ], spacing=6),
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        )

        sidebar = ft.Container(
            content=ft.Column([
                ft.Container(
                    content=ft.Row([
                        ft.Text("BridNet", size=20, weight=ft.FontWeight.BOLD,
                               color=ft.Colors.CYAN_200),
                        ft.Container(expand=True),
                        ft.IconButton(ft.Icons.EDIT_SQUARE, icon_size=18,
                                     icon_color=ft.Colors.WHITE54),
                    ]),
                    padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                ),
                ft.Container(
                    content=ft.TextField(hint_text="Поиск...", border_radius=20, filled=True,
                                        height=36, text_size=13, content_padding=ft.Padding.symmetric(horizontal=14, vertical=0),
                                        border_color=ft.Colors.TRANSPARENT),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=0),
                ),
                chat_list,
                ft.Divider(height=1, color=ft.Colors.WHITE10),
                mesh_bar,
            ]),
            width=280, bgcolor="#0d1117",
            border=ft.Border.only(right=ft.BorderSide(1, "#21262d")),
        )

        chat_area = ft.Column([
            ft.Container(
                content=ft.Row([
                    header,
                    ft.Container(expand=True),
                    ft.IconButton(ft.Icons.CALL, icon_color=ft.Colors.WHITE54, icon_size=20),
                    ft.IconButton(ft.Icons.VIDEOCAM, icon_color=ft.Colors.WHITE54, icon_size=20),
                    ft.IconButton(ft.Icons.MORE_VERT, icon_color=ft.Colors.WHITE54, icon_size=20),
                ]),
                padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                border=ft.Border.only(bottom=ft.BorderSide(1, "#21262d")),
            ),
            ft.Container(content=msgs_view, expand=True, padding=16),
            ft.Container(
                content=ft.Row([
                    ft.IconButton(ft.Icons.ATTACH_FILE, icon_color=ft.Colors.WHITE54, icon_size=20),
                    inp,
                    ft.IconButton(ft.Icons.SEND_ROUNDED, icon_color=ft.Colors.CYAN_200,
                                 icon_size=22, on_click=send),
                ], spacing=8),
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                border=ft.Border.only(top=ft.BorderSide(1, "#21262d")),
            ),
        ], expand=True)

        page.add(ft.Row([sidebar, chat_area], expand=True, spacing=0))

    ft.run(flet_main)


# ═══════════════════════════════════════════════════════════
# MODE: SDL2 window test
# ═══════════════════════════════════════════════════════════
def run_sdl2():
    """Open a real SDL2 window with BridEngine renderer."""
    try:
        import ctypes
        import sdl2
        import sdl2.ext
    except ImportError:
        print("\033[91m❌ PySDL2 не установлен!\033[0m")
        print("   pip install PySDL2 pysdl2-dll")
        sys.exit(1)

    sdl2.ext.init()
    window = sdl2.ext.Window("BridEngine — SDL2 Renderer", size=(1280, 720))
    window.show()

    surface = window.get_surface()
    running = True
    frame = 0
    t0 = sdl2.SDL_GetTicks()

    while running:
        events = sdl2.ext.get_events()
        for event in events:
            if event.type == sdl2.SDL_QUIT:
                running = False
            elif event.type == sdl2.SDL_KEYDOWN:
                if event.key.keysym.sym == sdl2.SDLK_ESCAPE:
                    running = False

        # Clear to dark background
        sdl2.ext.fill(surface, sdl2.ext.Color(13, 17, 23))

        # Draw colored rectangles (simulating UI elements)
        pixels = sdl2.ext.pixels2d(surface)

        # Sidebar background
        pixels[0:280, :] = 0xFF161b22

        # Header line
        pixels[280:920, 50:52] = 0xFF21262d

        # Chat bubbles (simple colored rects)
        # Incoming bubble
        pixels[300:600, 80:120] = 0xFF21262d
        # Outgoing bubble
        pixels[500:850, 140:180] = 0xFF1f6feb
        # Another incoming
        pixels[300:550, 200:240] = 0xFF21262d

        # Input bar background
        pixels[280:920, 680:720] = 0xFF161b22

        # Mesh status indicator (green dot)
        for x in range(20, 28):
            for y in range(695, 703):
                if (x-24)**2 + (y-699)**2 <= 16:
                    pixels[x][y] = 0xFF3fb950

        del pixels
        window.refresh()
        frame += 1

        sdl2.SDL_Delay(16)  # ~60fps

    elapsed = (sdl2.SDL_GetTicks() - t0) / 1000
    fps = frame / elapsed if elapsed > 0 else 0
    print(f"\033[92m✅ SDL2 window closed. {frame} frames in {elapsed:.1f}s ({fps:.0f} fps)\033[0m")
    sdl2.ext.quit()


# ═══════════════════════════════════════════════════════════
# MODE: TCP Chat (two terminals)
# ═══════════════════════════════════════════════════════════
def run_tcp_chat(port: int, connect_to: str = ""):
    """Real TCP chat between two processes."""
    import socket
    import threading
    import struct
    from engine.net.protocol import BlockProtoV2

    proto = BlockProtoV2()
    C = "\033[96m"
    G = "\033[92m"
    Y = "\033[93m"
    R = "\033[0m"
    DIM = "\033[90m"

    def recv_loop(sock, name):
        while True:
            try:
                header = sock.recv(4)
                if not header or len(header) < 4:
                    print(f"\n{Y}⚠ {name} disconnected{R}")
                    break
                msg_len = struct.unpack(">I", header)[0]
                data = sock.recv(msg_len)
                if data:
                    text = data.decode("utf-8", errors="replace")
                    print(f"\r{G}  ← {name}: {text}{R}")
                    print(f"  {C}> {R}", end="", flush=True)
            except Exception:
                break

    if connect_to:
        # CLIENT mode
        host, port_str = connect_to.rsplit(":", 1)
        port = int(port_str)
        print(f"{C}🔗 Connecting to {host}:{port}...{R}")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((host, port))
        print(f"{G}✅ Connected! Start chatting.{R}")
        print(f"{DIM}   Type message + Enter. Ctrl+C to quit.{R}\n")

        t = threading.Thread(target=recv_loop, args=(sock, "peer"), daemon=True)
        t.start()

        try:
            while True:
                text = input(f"  {C}> {R}")
                if text.strip():
                    data = text.encode("utf-8")
                    sock.sendall(struct.pack(">I", len(data)) + data)
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            sock.close()
    else:
        # SERVER mode
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", port))
        server.listen(1)
        print(f"{C}📡 Listening on port {port}...{R}")
        print(f"{DIM}   In another terminal run:{R}")
        print(f"{Y}   python -m bridengine --tcp-chat --connect 127.0.0.1:{port}{R}\n")

        conn, addr = server.accept()
        print(f"{G}✅ Peer connected from {addr[0]}:{addr[1]}{R}")
        print(f"{DIM}   Type message + Enter. Ctrl+C to quit.{R}\n")

        t = threading.Thread(target=recv_loop, args=(conn, f"peer@{addr[0]}"), daemon=True)
        t.start()

        try:
            while True:
                text = input(f"  {C}> {R}")
                if text.strip():
                    data = text.encode("utf-8")
                    conn.sendall(struct.pack(">I", len(data)) + data)
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            conn.close()
            server.close()


# ═══════════════════════════════════════════════════════════
# MODE: Engine info
# ═══════════════════════════════════════════════════════════
def show_info(mgr):
    print(f"""
\033[96m  Modules loaded: {mgr.loaded_count}/{len(mgr.module_names)}\033[0m
  Boot order: {' → '.join(mgr.module_names)}
  Services: {mgr.ctx.service_count}

\033[90m  Paths:
    kernel/    — EventLoop, ECS, Modules, Profiler, Config
    net/       — BlockProto, Transport, Router, DHT, Pool
    crypto/    — Signal, SenderKeys, Sealed, TLS
    data/      — Storage, Sync, Cache, Files
    media/     — Audio, Video, Player, WebRTC
    web/       — HTML, CSS, Layout, JS, Renderer
    ai/        — Ollama, Whisper, BotRuntime
    platform/  — MiniApps, Payments, Stars, Ads, Business...
    infra/     — Relay, Push, CDN, Broadcast, Moderation
    identity/  — Account, Contacts, Migration
    monetization/ — Premium, Analytics
    products/  — BridNet, BridBrowser, Unified, Release\033[0m
""")


# ═══════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════
def main():
    parser = argparse.ArgumentParser(description="BridEngine — Mesh Engine")
    parser.add_argument("--mode", choices=["messenger", "browser", "both"],
                        default="messenger")
    parser.add_argument("--dev", action="store_true")
    parser.add_argument("--sdl2", action="store_true", help="SDL2 window test")
    parser.add_argument("--tcp-chat", action="store_true", help="TCP chat demo")
    parser.add_argument("--port", type=int, default=9117)
    parser.add_argument("--connect", type=str, default="", help="Connect to host:port")
    parser.add_argument("--info", action="store_true")
    args = parser.parse_args()

    log = setup_logging(args.dev)
    print(BANNER)

    # SDL2 window — no module boot needed
    if args.sdl2:
        run_sdl2()
        return

    # TCP chat — minimal boot
    if args.tcp_chat:
        log.info("⚡ TCP Chat mode — port %d", args.port)
        run_tcp_chat(args.port, args.connect)
        return

    # Full engine boot
    mgr = boot_engine(args.dev)

    if args.info:
        show_info(mgr)
        return

    # Launch product
    log.info("")
    log.info("\033[1m\033[92m  🚀 Launching %s...\033[0m", args.mode)
    log.info("")

    run_flet(args.mode, mgr)

    # Shutdown
    mgr.stop_all()
    log.info("\033[90mGoodbye!\033[0m")


if __name__ == "__main__":
    main()
