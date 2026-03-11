"""BridEngine SDL2 App v2 — all screens registered."""
import ctypes, sys, time

try:
    import sdl2, sdl2.ext, sdl2.sdlttf as ttf
except ImportError:
    print("\033[91m pip install PySDL2 pysdl2-dll\033[0m")
    sys.exit(1)

from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.sdl2_renderer import FontManager
from engine.render.screen_manager import ScreenManager
from engine.render.chat_screen import ChatScreen
from engine.render.settings_screen import SettingsScreen
from engine.render.profile_screen import ProfileScreen
from engine.render.mesh_dashboard_screen import MeshDashboardScreen
from engine.render.call_screen import CallScreen
from engine.render.protocol_analyzer_screen import ProtocolAnalyzerScreen

def run():
    sdl2.ext.init()
    if ttf.TTF_Init() < 0:
        return
    WIN_W, WIN_H = 1280, 720
    window = sdl2.SDL_CreateWindow(
        "BridNet v2.0 — BridEngine".encode(),
        sdl2.SDL_WINDOWPOS_CENTERED, sdl2.SDL_WINDOWPOS_CENTERED,
        WIN_W, WIN_H,
        sdl2.SDL_WINDOW_SHOWN | sdl2.SDL_WINDOW_RESIZABLE)
    renderer = sdl2.SDL_CreateRenderer(window, -1,
        sdl2.SDL_RENDERER_ACCELERATED | sdl2.SDL_RENDERER_PRESENTVSYNC)
    font_mgr = FontManager()
    backend = SDL2Backend(renderer, font_mgr)

    sm = ScreenManager()
    sm.register(ChatScreen())
    sm.register(SettingsScreen())
    sm.register(ProfileScreen())
    sm.register(MeshDashboardScreen())
    sm.register(CallScreen())
    sm.register(ProtocolAnalyzerScreen())
    sm.navigate("chat")

    sdl2.SDL_StartTextInput()
    running = True
    frame = 0
    t0 = time.time()

    while running:
        event = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(event):
            if event.type == sdl2.SDL_QUIT:
                running = False
            elif event.type == sdl2.SDL_KEYDOWN:
                sym = event.key.keysym.sym
                mod = event.key.keysym.mod
                if sym == sdl2.SDLK_ESCAPE and sm.active and sm.active.name == "chat":
                    running = False
                elif sym == sdl2.SDLK_F1:
                    sm.navigate("settings")
                elif sym == sdl2.SDLK_F2:
                    sm.navigate("profile")
                elif sym == sdl2.SDLK_F3:
                    sm.navigate("mesh")
                elif sym == sdl2.SDLK_F4:
                    sm.navigate("analyzer")
                elif sym == sdl2.SDLK_F5:
                    sm.navigate("call")
                else:
                    sm.on_key(sym, mod)
            elif event.type == sdl2.SDL_TEXTINPUT:
                sm.on_text(event.text.text.decode("utf-8", errors="replace"))
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN:
                sm.on_mouse_down(event.button.x, event.button.y, event.button.button)
            elif event.type == sdl2.SDL_MOUSEWHEEL:
                sm.on_scroll(event.wheel.x, event.wheel.y)

        bg = Color.from_hex("0d0d15")
        sdl2.SDL_SetRenderDrawColor(renderer, bg.r, bg.g, bg.b, 255)
        sdl2.SDL_RenderClear(renderer)
        sm.paint(backend)

        frame += 1
        elapsed = time.time() - t0
        if elapsed > 0:
            ww, wh = ctypes.c_int(0), ctypes.c_int(0)
            sdl2.SDL_GetWindowSize(window, ww, wh)
            backend.draw_text(f"{frame/elapsed:.0f}fps", ww.value - 60, 6,
                              color=Color.from_hex("555570"), font_size=11)
            nav = "F1:Settings F2:Profile F3:Mesh F4:Analyzer F5:Call"
            backend.draw_text(nav, ww.value // 2 - 180, wh.value - 18,
                              color=Color.from_hex("555570"), font_size=10)
        sdl2.SDL_RenderPresent(renderer)

    font_mgr.close()
    sdl2.SDL_StopTextInput()
    sdl2.SDL_DestroyRenderer(renderer)
    sdl2.SDL_DestroyWindow(window)
    sdl2.ext.quit()
    elapsed = time.time() - t0
    print(f"\033[92m\u2705 {frame} frames, {elapsed:.1f}s, {frame/elapsed:.0f}fps\033[0m")

if __name__ == "__main__":
    run()
