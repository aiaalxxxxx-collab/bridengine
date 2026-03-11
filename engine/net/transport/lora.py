import asyncio,struct,socket
from os import urandom
from collections import deque
from .base import Transport,TransportType,TransportState
EMU_BASE=17700

class LoRaTransport(Transport):
    def __init__(s,port=None):
        super().__init__(TransportType.LORA);s._sp=port;s._ser=None;s._mode=None
        s._sock=None;s._ep=0;s._epeers=set();s._seen=deque(maxlen=2000);s._mid=None;s._tasks=[]
    async def start(s,**kw):
        s._mid=kw.get("my_id",urandom(8));s.state=TransportState.STARTING
        hw=s._sp or s._detect()
        if hw:
            try:import serial;s._ser=serial.Serial(hw,9600,timeout=0.1);s._mode="hw";s.state=TransportState.RUNNING;return True
            except:pass
        s._mode="emu";s._ep=EMU_BASE+int.from_bytes(s._mid[:2],"big")%100
        try:
            sk=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sk.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            sk.bind(("0.0.0.0",s._ep));sk.setblocking(False);s._sock=sk;s.state=TransportState.RUNNING;return True
        except:s.state=TransportState.ERROR;return False
    async def stop(s):
        s.state=TransportState.STOPPED;[t.cancel() for t in s._tasks]
        if s._ser:
            try:s._ser.close()
            except:pass
        if s._sock:
            try:s._sock.close()
            except:pass
    async def send(s,pid,data):
        if not s.is_running or len(data)>172:return False
        if s._mode=="emu" and s._sock:
            frame=b"\x10\x0c"+pid[:8]+(s._mid or b"\x00"*8)+data
            for p in s._epeers:
                try:s._sock.sendto(frame,("127.0.0.1",p))
                except:pass
            s.stats.record_tx(len(data));return True
        return False
    def is_available(s):return True
    @staticmethod
    def _detect():
        try:
            import serial.tools.list_ports
            for p in serial.tools.list_ports.comports():
                if any(k in(p.description or"").lower()for k in("cp210","ch340","ft232","lora")):return p.device
        except:pass
        return None
    @property
    def mode(s):return s._mode or"off"
