import asyncio,struct,time
from binascii import crc32
from .base import Transport,TransportType,TransportState
FRAG_MTU=240

class BLETransport(Transport):
    def __init__(s):super().__init__(TransportType.BLE);s.peers={};s._rb={};s._bt={};s._tasks=[]
    async def start(s,**kw):s.state=TransportState.RUNNING;return True
    async def stop(s):s.state=TransportState.STOPPED;[t.cancel() for t in s._tasks]
    async def send(s,pid,data):
        if not s.is_running:return False
        addr=s._resolve(pid)
        if not addr:return False
        try:
            from bleak import BleakClient
            async with BleakClient(addr,timeout=5.0) as c:
                mtu=min(getattr(c,"mtu_size",FRAG_MTU)-3,FRAG_MTU)
                for f in s._fragment(data,mtu):await c.write_gatt_char("b10c4e7f-8a3d-4f2e-9c1b-d5e6f7a8b9c1",f,response=False)
            s.stats.record_tx(len(data));return True
        except:return False
    def is_available(s):
        try:import bleak;return True
        except:return False
    def _resolve(s,pid):
        h=pid.hex()[:6]
        for a in s.peers:
            if h in a.replace(":","").lower():return a
        return None
    @staticmethod
    def _fragment(data,mtu=FRAG_MTU):
        cs=max(mtu-8,1);tot=(len(data)+cs-1)//cs;out=[]
        for i in range(tot):
            p=data[i*cs:(i+1)*cs];out.append(struct.pack("!HH",i,tot)+p+struct.pack("!I",crc32(p)&0xFFFFFFFF))
        return out
    def reassemble(s,addr,frame):
        if len(frame)<8:return None
        sq,tot=struct.unpack("!HH",frame[:4]);pl=frame[4:-4];fc=struct.unpack("!I",frame[-4:])[0]
        if crc32(pl)&0xFFFFFFFF!=fc or tot<=0:return None
        if tot==1:return pl
        now=time.monotonic()
        if addr not in s._rb or(now-s._bt.get(addr,0))>30:s._rb[addr]={}
        s._rb[addr][sq]=pl;s._bt[addr]=now
        if len(s._rb[addr])==tot:
            try:d=b"".join(s._rb[addr][i] for i in range(tot))
            except KeyError:d=None
            del s._rb[addr];del s._bt[addr];return d
        return None
    @property
    def discovered_peers(s):return len(s.peers)
