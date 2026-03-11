import asyncio,struct,logging
from typing import Dict,Tuple
from .base import Transport,TransportType,TransportState
log=logging.getLogger("engine.net.tcp")

class TCPTransport(Transport):
    def __init__(s,port=7780):
        super().__init__(TransportType.TCP);s.port=port;s._server=None;s._conns={};s._addrs={};s._tasks=[]
    async def start(s,**kw):
        try:s.state=TransportState.STARTING;s._server=await asyncio.start_server(s._on_conn,"0.0.0.0",s.port);s.state=TransportState.RUNNING;return True
        except OSError:s.state=TransportState.ERROR;return False
    async def stop(s):
        s.state=TransportState.STOPPED
        for t in s._tasks:t.cancel()
        for _,(r,w) in list(s._conns.items()):
            try:w.close();await w.wait_closed()
            except:pass
        s._conns.clear()
        if s._server:s._server.close();await s._server.wait_closed()
    async def send(s,pid,data):
        if not s.is_running:return False
        if pid in s._conns:
            r,w=s._conns[pid]
            if not w.is_closing():
                try:w.write(struct.pack("!I",len(data))+data);await w.drain();s.stats.record_tx(len(data));return True
                except:s._conns.pop(pid,None)
        if pid in s._addrs:
            ip,port=s._addrs[pid]
            try:
                r,w=await asyncio.wait_for(asyncio.open_connection(ip,port),timeout=5.0)
                s._conns[pid]=(r,w);w.write(struct.pack("!I",len(data))+data);await w.drain();s.stats.record_tx(len(data));return True
            except:pass
        return False
    def is_available(s):return True
    def register_peer(s,pid,ip,port):s._addrs[pid]=(ip,port)
    async def _on_conn(s,reader,writer):
        pid=None
        try:
            while s.is_running:
                raw=await asyncio.wait_for(reader.readexactly(4),timeout=60);ln=struct.unpack("!I",raw)[0]
                if ln==0 or ln>10_000_000:break
                data=await asyncio.wait_for(reader.readexactly(ln),timeout=30)
                if len(data)>=8 and pid is None:pid=data[:8];s._conns[pid]=(reader,writer);s._emit_peer(pid,f"tcp-{pid.hex()[:8]}")
                s._emit_message(pid or b"\x00"*8,data)
        except:pass
        finally:
            if pid:s._conns.pop(pid,None)
            writer.close()
    @property
    def connected_peers(s):return len(s._conns)
