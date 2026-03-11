import asyncio,struct
from .base import Transport,TransportType,TransportState

class TorTransport(Transport):
    def __init__(s,sp=9050):super().__init__(TransportType.TOR);s._sp=sp;s._onion=None;s._map={};s._mid=None
    async def start(s,**kw):
        s._mid=kw.get("my_id")
        try:
            from stem.control import Controller;loop=asyncio.get_running_loop()
            ctrl=await loop.run_in_executor(None,Controller.from_port,"127.0.0.1",9051)
            await loop.run_in_executor(None,ctrl.authenticate)
            resp=await loop.run_in_executor(None,lambda:ctrl.create_ephemeral_hidden_service({80:7783},await_publication=False))
            s._onion=resp.service_id+".onion";s.state=TransportState.RUNNING;return True
        except ImportError:s.state=TransportState.STOPPED;return False
        except:s.state=TransportState.ERROR;return False
    async def stop(s):s.state=TransportState.STOPPED
    async def send(s,pid,data):
        onion=s._map.get(pid)
        if not onion:return False
        try:
            import socks;loop=asyncio.get_running_loop();sk=socks.socksocket()
            sk.set_proxy(socks.SOCKS5,"127.0.0.1",s._sp);sk.settimeout(30)
            await loop.run_in_executor(None,sk.connect,(onion,80));sk.setblocking(False)
            r,w=await asyncio.open_connection(sock=sk);pl=(s._mid or b"\x00"*8)+data
            w.write(struct.pack("!I",len(pl))+pl);await w.drain();w.close();s.stats.record_tx(len(data));return True
        except:return False
    def is_available(s):
        try:import socks,stem;return True
        except:return False
    def register_peer(s,pid,onion):s._map[pid]=onion
    @property
    def onion_address(s):return s._onion
