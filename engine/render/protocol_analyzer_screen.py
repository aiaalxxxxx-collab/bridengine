"""BridEngine Protocol Analyzer — dev mode packet feed."""
import time
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen

PROTO_NAMES = {
    1:"MSG", 2:"ACK", 3:"READ", 4:"TYPING", 5:"FILE", 6:"KEY",
    7:"GROUP", 8:"CHAN", 9:"BOT", 100:"PRESENCE", 120:"REACTION",
    125:"STORY", 128:"SOS", 129:"DEADDROP", 130:"WALKIE", 131:"MESHROOM",
}

class PacketEntry:
    def __init__(self, ptype: int, size: int, peer: str, direction: str):
        self.ts = time.time()
        self.ptype = ptype
        self.size = size
        self.peer = peer
        self.direction = direction

    @property
    def type_name(self) -> str:
        return PROTO_NAMES.get(self.ptype, f"UNK({self.ptype})")

class ProtocolAnalyzer:
    def __init__(self):
        self.packets: list = []
        self.filter_type: int = 0
        self.paused = False
        self.max_packets = 200

    def log(self, ptype: int, size: int, peer: str, direction: str = "rx"):
        if not self.paused:
            self.packets.append(PacketEntry(ptype, size, peer, direction))
            if len(self.packets) > self.max_packets:
                self.packets.pop(0)

    def clear(self):
        self.packets.clear()

class ProtocolAnalyzerScreen(Screen):
    def __init__(self):
        super().__init__(name="analyzer")
        self.analyzer = ProtocolAnalyzer()
        self.scroll_y = 0.0
        self._seed_demo()

    def _seed_demo(self):
        import random
        peers = ["Alice","Bob","Devs","Urui"]
        for _ in range(30):
            self.analyzer.log(
                random.choice([1,2,3,4,5,100,120]),
                random.randint(32, 2048),
                random.choice(peers),
                random.choice(["tx","rx"]))

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("mesh")
        elif sym == sdl2.SDLK_SPACE:
            self.analyzer.paused = not self.analyzer.paused
        elif sym == sdl2.SDLK_c:
            self.analyzer.clear()

    def on_scroll(self, dx, dy):
        self.scroll_y = max(0, self.scroll_y - dy * 20)

    def paint(self, r: SDL2Backend):
        import ctypes, sdl2
        ww, wh = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0d0d15"))
        r.draw_text("🔬 Protocol Analyzer", 20, 12, color=Color.from_hex("7c5ce7"), font_size=18)
        status = "⏸ PAUSED" if self.analyzer.paused else "● LIVE"
        sc = "ffa502" if self.analyzer.paused else "2ed573"
        r.draw_text(status, 220, 14, color=Color.from_hex(sc), font_size=14)
        r.draw_text(f"Packets: {len(self.analyzer.packets)}", 350, 14,
                    color=Color.from_hex("8888a8"), font_size=13)
        r.draw_text("SPACE=pause  C=clear  ESC=back", w - 280, 14,
                    color=Color.from_hex("555570"), font_size=11)

        r.draw_rect(0, 40, w, 24, color=Color.from_hex("12121e"))
        headers = [("TIME",80),("DIR",40),("TYPE",80),("PEER",100),("SIZE",60),("HEX",200)]
        hx = 12
        for label, cw in headers:
            r.draw_text(label, hx, 44, color=Color.from_hex("555570"), font_size=11)
            hx += cw

        py = 68 - int(self.scroll_y)
        for pkt in reversed(self.analyzer.packets[-50:]):
            if py < 40 or py > h:
                py += 22
                continue
            dc = "2ed573" if pkt.direction == "rx" else "58a6ff"
            ts = time.strftime("%H:%M:%S", time.localtime(pkt.ts))
            col_x = 12
            r.draw_text(ts, col_x, py, color=Color.from_hex("555570"), font_size=11)
            col_x += 80
            r.draw_text(pkt.direction.upper(), col_x, py, color=Color.from_hex(dc), font_size=11)
            col_x += 40
            r.draw_text(pkt.type_name, col_x, py, color=Color.from_hex("f0f0f5"), font_size=11)
            col_x += 80
            r.draw_text(pkt.peer, col_x, py, color=Color.from_hex("8888a8"), font_size=11)
            col_x += 100
            r.draw_text(f"{pkt.size}B", col_x, py, color=Color.from_hex("8888a8"), font_size=11)
            col_x += 60
            hexd = f"{pkt.ptype:02x} {pkt.size:04x} ..."
            r.draw_text(hexd, col_x, py, color=Color.from_hex("555570"), font_size=11)
            py += 22
