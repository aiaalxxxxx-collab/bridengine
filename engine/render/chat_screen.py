"""chat_screen.py — Main chat screen composing header, bubbles, input."""
import ctypes
from engine.render.sdl2_backend import SDL2Backend, Color
from engine.render.screen_manager import Screen
from engine.render.chat_header import ChatHeader
from engine.render.chat_bubbles import MessageBubble, BubbleRenderer
from engine.render.chat_input import ChatInput


class ChatScreen(Screen):
    def __init__(self):
        super().__init__(name="chat")
        self.header = ChatHeader()
        self.input = ChatInput()
        self.messages = []
        self.scroll_y = 0

        self.header.name = "Alice"
        self.header.avatar_letter = "A"
        self.header.status = "online"

        self._seed_messages()

    def _seed_messages(self):
        self.messages = [
            MessageBubble("Hey! Mesh test OK?", outgoing=False,
                          time="14:28", reply_name=""),
            MessageBubble("Yes! WiFi→BLE failover works", outgoing=True,
                          time="14:30", read=True),
            MessageBubble("LoRa latency?", outgoing=False, time="14:31"),
            MessageBubble("~800ms, acceptable for DTN", outgoing=True,
                          time="14:32", read=True,
                          reactions={"👍": 1, "🔥": 1}),
        ]

    def on_key(self, sym, mod):
        import sdl2
        if sym == sdl2.SDLK_ESCAPE:
            self.navigate("sidebar")
        elif sym == sdl2.SDLK_UP:
            self.scroll_y = max(0, self.scroll_y - 40)
        elif sym == sdl2.SDLK_DOWN:
            self.scroll_y += 40
        else:
            self.input.on_key(sym, mod)

    def on_text(self, text: str):
        self.input.on_text(text)

    def paint(self, r: SDL2Backend):
        import ctypes as ct, sdl2
        ww, wh = ct.c_int(0), ct.c_int(0)
        sdl2.SDL_GetRendererOutputSize(r.renderer, ww, wh)
        w, h = ww.value, wh.value

        r.draw_rect(0, 0, w, h, color=Color.from_hex("0a0a12"))

        self.header.paint(r, 0, 0, w)

        msg_y = 64 - self.scroll_y
        for msg in self.messages:
            if msg_y > h - 70:
                break
            if msg_y + msg.height(w) > 56:
                BubbleRenderer.paint(r, msg, 0, msg_y, w)
            msg_y += msg.height(w) + 8

        self.input.paint(r, 0, h, w)
