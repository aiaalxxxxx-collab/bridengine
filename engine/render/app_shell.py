"""app_shell.py — Main window, screen router, global keys."""
import time

from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import ScreenManager


class AppShell:
    def __init__(self, width=1200, height=800, title="BridNet v2.0"):
        self.backend = SDL2Backend(width, height, title)
        self.sm = ScreenManager()
        self.running = True
        self.fps = 60
        self.show_fps = False
        self._frame_count = 0
        self._fps_time = time.time()
        self._current_fps = 0

    def register_screens(self):
        from engine.render.sidebar_screen import SidebarScreen
        from engine.render.chat_screen import ChatScreen
        from engine.render.settings_screen import SettingsScreen
        from engine.render.profile_screen import ProfileScreen
        from engine.render.mesh_dashboard_screen import MeshDashboardScreen
        from engine.render.protocol_analyzer_screen import ProtocolAnalyzerScreen
        from engine.render.call_screen import CallScreen
        from engine.render.social_ui_screen import SocialScreen

        for scr in [SidebarScreen(), ChatScreen(), SettingsScreen(),
                     ProfileScreen(), MeshDashboardScreen(),
                     ProtocolAnalyzerScreen(), CallScreen(), SocialScreen()]:
            self.sm.register(scr)
        self.sm.navigate("sidebar")

    def run(self):
        import sdl2
        self.register_screens()
        target_dt = 1.0 / self.fps

        while self.running:
            t0 = time.time()
            event = sdl2.SDL_Event()
            while sdl2.SDL_PollEvent(event):
                if event.type == sdl2.SDL_QUIT:
                    self.running = False
                elif event.type == sdl2.SDL_KEYDOWN:
                    sym = event.key.keysym.sym
                    mod = event.key.keysym.mod
                    if sym == sdl2.SDLK_F11:
                        self.show_fps = not self.show_fps
                    elif sym == sdl2.SDLK_q and (mod & sdl2.KMOD_CTRL):
                        self.running = False
                    else:
                        self._route_global(sym, mod)
                        if self.sm.current:
                            self.sm.current.on_key(sym, mod)
                elif event.type == sdl2.SDL_TEXTINPUT:
                    if self.sm.current and hasattr(self.sm.current, "on_text"):
                        self.sm.current.on_text(
                            event.text.text.decode("utf-8", errors="replace"))

            self.backend.clear(Color(10, 10, 18))
            if self.sm.current:
                self.sm.current.paint(self.backend)
            if self.show_fps:
                self.backend.draw_text(f"FPS: {self._current_fps}", 10, 10,
                                       color=Color(46, 213, 115), font_size=12)
            self.backend.present()

            self._frame_count += 1
            now = time.time()
            if now - self._fps_time >= 1.0:
                self._current_fps = self._frame_count
                self._frame_count = 0
                self._fps_time = now
            elapsed = now - t0
            if elapsed < target_dt:
                sdl2.SDL_Delay(int((target_dt - elapsed) * 1000))

        self.backend.destroy()

    def _route_global(self, sym, mod):
        import sdl2
        routes = {
            sdl2.SDLK_F1: "settings", sdl2.SDLK_F2: "profile",
            sdl2.SDLK_F3: "mesh_dashboard", sdl2.SDLK_F4: "protocol_analyzer",
            sdl2.SDLK_F5: "call", sdl2.SDLK_F6: "social",
        }
        target = routes.get(sym)
        if target:
            self.sm.navigate(target)
