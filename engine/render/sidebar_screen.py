"""BridEngine Sidebar — chat list, folders, search, unread badges."""
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen
import time, math

class SidebarScreen(Screen):
    def __init__(self):
        super().__init__(name="sidebar")
        self.selected = 0
        self.scroll_y = 0
        self.search_text = ""
        self.search_active = False
        self.folder_idx = 0
        self.folders = ["All","Personal","Work","Channels","Bots"]

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_UP:
            self.selected = max(0, self.selected - 1)
        elif sym == sdl2.SDLK_DOWN:
            self.selected += 1
        elif sym == sdl2.SDLK_RETURN:
            self.navigate("chat")
        elif sym == sdl2.SDLK_TAB:
            self.folder_idx = (self.folder_idx + 1) % len(self.folders)
        elif sym == sdl2.SDLK_SLASH:
            self.search_active = not self.search_active

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value
        sw = min(320, w // 3)

        r.draw_rect(0, 0, sw, h, color=Color.from_hex("0d0d15"))
        r.draw_rect(sw - 1, 0, 1, h, color=Color.from_hex("1e1e34"))

        # Header
        r.draw_text("☰ BridNet", 16, 14, color=Color.from_hex("7c5ce7"), font_size=18)
        r.draw_circle(sw - 30, 20, 14, color=Color.from_hex("1e1e34"))
        r.draw_text("✏", sw - 38, 12, color=Color.from_hex("8888a8"), font_size=14)

        # Search bar
        sy = 50
        if self.search_active:
            r.draw_rect(12, sy, sw - 24, 32, color=Color.from_hex("1e1e34"), corner_radius=16)
            r.draw_text(self.search_text or "Search…", 24, sy + 7,
                        color=Color.from_hex("555570"), font_size=13)
        else:
            r.draw_rect(12, sy, sw - 24, 32, color=Color.from_hex("12121e"), corner_radius=16)
            r.draw_text("🔍 Search", 24, sy + 7,
                        color=Color.from_hex("555570"), font_size=13)

        # Folder tabs
        fy = 92
        fx = 12
        for i, fname in enumerate(self.folders):
            c = "7c5ce7" if i == self.folder_idx else "555570"
            bg = "1e1e34" if i == self.folder_idx else "0d0d15"
            tw = len(fname) * 8 + 16
            r.draw_rect(fx, fy, tw, 26, color=Color.from_hex(bg), corner_radius=13)
            r.draw_text(fname, fx + 8, fy + 5, color=Color.from_hex(c), font_size=12)
            fx += tw + 6

        # Chat list
        chats = [
            {"name":"Alice 🔐","msg":"See you tomorrow!","time":"14:32","unread":0,"online":True},
            {"name":"Dev Team 💻","msg":"Patch merged ✅","time":"14:28","unread":3,"online":False},
            {"name":"Bob 📡","msg":"LoRa test OK","time":"13:55","unread":0,"online":True},
            {"name":"Mesh Alerts 🤖","msg":"5 peers online","time":"13:40","unread":12,"online":False},
            {"name":"Saved Messages","msg":"TODO: fix sidebar","time":"12:00","unread":0,"online":False},
            {"name":"BridFather Bot","msg":"/start","time":"11:30","unread":1,"online":False},
        ]
        cy = 128
        for i, chat in enumerate(chats):
            if cy > h - 60:
                break
            sel = i == self.selected
            if sel:
                r.draw_rect(4, cy, sw - 8, 64, color=Color.from_hex("1e1e34"), corner_radius=10)

            # Avatar circle
            r.draw_circle(32, cy + 32, 22, color=Color.from_hex("2d2d44"))
            r.draw_text(chat["name"][0], 24, cy + 20,
                        color=Color.from_hex("f0f0f5"), font_size=18)
            if chat["online"]:
                r.draw_circle(48, cy + 48, 6, color=Color.from_hex("2ed573"))

            # Name + time
            r.draw_text(chat["name"], 62, cy + 10,
                        color=Color.from_hex("f0f0f5"), font_size=14)
            r.draw_text(chat["time"], sw - 50, cy + 12,
                        color=Color.from_hex("555570"), font_size=11)

            # Last message
            r.draw_text(chat["msg"][:30], 62, cy + 34,
                        color=Color.from_hex("8888a8"), font_size=12)

            # Unread badge
            if chat["unread"] > 0:
                bw = max(20, len(str(chat["unread"])) * 8 + 10)
                r.draw_rect(sw - 20 - bw, cy + 34, bw, 20,
                            color=Color.from_hex("7c5ce7"), corner_radius=10)
                r.draw_text(str(chat["unread"]), sw - 16 - bw, cy + 37,
                            color=Color.from_hex("f0f0f5"), font_size=11)
            cy += 68

        # Bottom nav
        r.draw_rect(0, h - 52, sw, 52, color=Color.from_hex("0a0a12"))
        icons = [("💬",0),("📞",1),("👥",2),("⚙️",3)]
        ix = sw // 8
        for emoji, idx in icons:
            r.draw_text(emoji, ix, h - 38, font_size=20)
            ix += sw // 4
