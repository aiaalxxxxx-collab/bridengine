import asyncio,struct
from .base import Transport,TransportType,TransportState

class WiFiDirectTransport(Transport):
    def __init__(s,port=7782):super().__init__(TransportType.WIFI_DIRECT);s.port=port;s._peers={}
    async def start(s,**kw):s.state=TransportState.RUNNING;return True
    async def stop(s):s.state=TransportState.STOPPED
    async def send(s,pid,data):
        ip=s._peers.get(pid)
        if not ip:return False
        try:
            r,w=await asyncio.wait_for(asyncio.open_connection(ip,s.port),timeout=5.0)
            w.write(struct.pack("!I",len(data))+data);await w.drain();w.close();await w.wait_closed();s.stats.record_tx(len(data));return True
        except:return False
    def is_available(s):import sys;return sys.platform in("linux","win32","android")
    def register_peer(s,pid,ip):s._peers[pid]=ip;s._emit_peer(pid,f"wifid-{pid.hex()[:8]}")
