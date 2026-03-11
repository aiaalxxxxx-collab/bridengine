import asyncio,struct,base64,os
from .base import Transport,TransportType,TransportState

class WebSocketTransport(Transport):
    def __init__(s):super().__init__(TransportType.WEBSOCKET);s._r=None;s._w=None
    async def start(s,**kw):s.state=TransportState.RUNNING;return True
    async def stop(s):
        if s._w and not s._w.is_closing():s._w.write(s._build_frame(b"",opcode=0x8))
        s.state=TransportState.STOPPED
    async def send(s,pid,data):return await s.send_text(data.decode("utf-8",errors="replace"))
    def is_available(s):return True
    async def connect(s,url):
        import ssl as _s;from urllib.parse import urlparse
        p=urlparse(url);host=p.hostname or"";port=p.port or(443 if p.scheme=="wss"else 80)
        ctx=_s.create_default_context()if p.scheme=="wss"else None
        try:
            s._r,s._w=await asyncio.open_connection(host,port,ssl=ctx)
            key=base64.b64encode(os.urandom(16)).decode()
            hs=f"GET {p.path or'/'} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            s._w.write(hs.encode());await s._w.drain();resp=await asyncio.wait_for(s._r.read(4096),timeout=10);return b"101"in resp
        except:return False
    async def send_text(s,text):
        if not s._w or s._w.is_closing():return False
        try:s._w.write(s._build_frame(text.encode("utf-8"),opcode=0x1));await s._w.drain();s.stats.record_tx(len(text));return True
        except:return False
    @staticmethod
    def _build_frame(data,opcode=0x1):
        f=bytearray();f.append(0x80|opcode);mk=os.urandom(4);n=len(data)
        if n<126:f.append(0x80|n)
        elif n<65536:f.append(0x80|126);f.extend(struct.pack("!H",n))
        else:f.append(0x80|127);f.extend(struct.pack("!Q",n))
        f.extend(mk);f.extend(bytes(b^mk[i%4]for i,b in enumerate(data)));return bytes(f)
