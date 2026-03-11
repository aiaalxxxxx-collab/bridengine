import asyncio,struct,os
from .base import Transport,TransportType,TransportState

class DNSResolver(Transport):
    def __init__(s,servers=None):super().__init__(TransportType.DNS);s.servers=servers or["8.8.8.8","1.1.1.1"];s._cache={}
    async def start(s,**kw):s.state=TransportState.RUNNING;return True
    async def stop(s):s.state=TransportState.STOPPED;s._cache.clear()
    async def send(s,pid,data):return False
    def is_available(s):return True
    async def resolve(s,domain,timeout=5.0):
        if domain in s._cache:return s._cache[domain]
        q=s._build_query(domain)
        for sv in s.servers:
            try:
                loop=asyncio.get_running_loop();tr,pr=await loop.create_datagram_endpoint(lambda:_DP(),remote_addr=(sv,53))
                tr.sendto(q)
                try:
                    data=await asyncio.wait_for(pr.response,timeout=timeout);ip=s._parse(data)
                    if ip:s._cache[domain]=ip;tr.close();return ip
                except asyncio.TimeoutError:pass
                tr.close()
            except:pass
        return None
    @staticmethod
    def _build_query(domain):
        tid=os.urandom(2);fl=struct.pack("!H",0x0100);cn=struct.pack("!HHHH",1,0,0,0);q=b""
        for p in domain.split("."):q+=bytes([len(p)])+p.encode()
        q+=b"\x00"+struct.pack("!HH",1,1);return tid+fl+cn+q
    @staticmethod
    def _parse(data):
        if len(data)<12:return None
        an=struct.unpack("!H",data[6:8])[0];pos=12
        while pos<len(data)and data[pos]!=0:pos+=data[pos]+1
        pos+=5
        for _ in range(an):
            if pos+12>len(data):break
            if data[pos]&0xC0==0xC0:pos+=2
            else:
                while pos<len(data)and data[pos]!=0:pos+=data[pos]+1
                pos+=1
            if pos+10>len(data):break
            rt=struct.unpack("!H",data[pos:pos+2])[0];rl=struct.unpack("!H",data[pos+8:pos+10])[0];pos+=10
            if rt==1 and rl==4:return f"{data[pos]}.{data[pos+1]}.{data[pos+2]}.{data[pos+3]}"
            pos+=rl
        return None
    @property
    def cache_size(s):return len(s._cache)

class _DP(asyncio.DatagramProtocol):
    def __init__(s):s.response=asyncio.get_event_loop().create_future()
    def connection_made(s,tr):s.transport=tr
    def datagram_received(s,data,addr):
        if not s.response.done():s.response.set_result(data)
