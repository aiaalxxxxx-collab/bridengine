import asyncio,ssl as _ssl
from dataclasses import dataclass
from typing import Dict
from urllib.parse import urlparse
from .base import Transport,TransportType,TransportState

@dataclass
class HTTPResponse:
    status:int=0;headers:Dict[str,str]=None;body:bytes=b"";url:str=""
    def __post_init__(s):
        if s.headers is None:s.headers={}
    @property
    def text(s):return s.body.decode("utf-8",errors="replace")
    @property
    def ok(s):return 200<=s.status<400

class HTTPClient(Transport):
    def __init__(s,timeout=30.0):super().__init__(TransportType.HTTP);s._to=timeout
    async def start(s,**kw):s.state=TransportState.RUNNING;return True
    async def stop(s):s.state=TransportState.STOPPED
    async def send(s,pid,data):return False
    def is_available(s):return True
    async def fetch(s,url,method="GET",headers=None,body=None):
        p=urlparse(url);host=p.hostname or"";port=p.port or(443 if p.scheme=="https"else 80)
        path=(p.path or"/")+(f"?{p.query}"if p.query else"")
        ctx=_ssl.create_default_context()if p.scheme=="https"else None
        try:
            rd,wr=await asyncio.wait_for(asyncio.open_connection(host,port,ssl=ctx),timeout=s._to)
            rh={"Host":host,"User-Agent":"BridEngine/0.1","Accept":"*/*","Connection":"close"}
            if headers:rh.update(headers)
            if body and method in("POST","PUT","PATCH"):rh["Content-Length"]=str(len(body))
            raw=(f"{method} {path} HTTP/1.1\r\n"+"".join(f"{k}: {v}\r\n"for k,v in rh.items())+"\r\n").encode()
            if body:raw+=body
            wr.write(raw);await wr.drain();resp=await asyncio.wait_for(rd.read(10_000_000),timeout=s._to);wr.close()
            he=resp.find(b"\r\n\r\n")
            if he==-1:return HTTPResponse(status=0,body=resp,url=url)
            hp=resp[:he].decode("utf-8",errors="replace");lines=hp.split("\r\n")
            st=int(lines[0].split(" ")[1])if len(lines[0].split(" "))>1 else 0
            rhdrs={}
            for ln in lines[1:]:
                if ": "in ln:k,v=ln.split(": ",1);rhdrs[k.lower()]=v
            s.stats.record_rx(len(resp[he+4:]));return HTTPResponse(status=st,headers=rhdrs,body=resp[he+4:],url=url)
        except:return HTTPResponse(status=0,url=url)
