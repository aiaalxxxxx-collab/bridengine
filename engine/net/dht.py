"""BOSS 15: DHT Kademlia"""
import os,struct,asyncio,hashlib,time
from dataclasses import dataclass
from typing import Dict,List,Optional,Tuple
K=8;ID_BITS=160
PING=0;PONG=1;FIND_NODE=2;FIND_VALUE=3;STORE=4
STUN_SERVERS=[("stun.l.google.com",19302),("stun1.l.google.com",19302)]
STUN_MAGIC=0x2112A442

@dataclass
class Peer:
    id:bytes;addr:Tuple[str,int];last_seen:float=0.0

class RoutingTable:
    def __init__(s,mid):s.my_id=mid;s.buckets=[[]for _ in range(ID_BITS)]
    def distance(s,a,b):return int.from_bytes(bytes(x^y for x,y in zip(a,b)),"big")
    def bucket_index(s,nid):d=s.distance(s.my_id,nid);return 0 if d==0 else d.bit_length()-1
    def add(s,p):
        idx=s.bucket_index(p.id);b=s.buckets[idx]
        for i,x in enumerate(b):
            if x.id==p.id:b[i]=p;p.last_seen=time.time();return
        if len(b)<K:p.last_seen=time.time();b.append(p)
    def closest(s,target,count=K):
        a=[p for b in s.buckets for p in b];a.sort(key=lambda p:s.distance(p.id,target));return a[:count]
    def remove(s,nid):idx=s.bucket_index(nid);s.buckets[idx]=[p for p in s.buckets[idx]if p.id!=nid]
    @property
    def size(s):return sum(len(b)for b in s.buckets)

class _Proto(asyncio.DatagramProtocol):
    def __init__(s,node):s.node=node;s.transport=None
    def connection_made(s,tr):s.transport=tr
    def datagram_received(s,data,addr):asyncio.ensure_future(s.node._handle(data,addr))
    def send(s,data,addr):
        if s.transport:s.transport.sendto(data,addr)

class KademliaNode:
    def __init__(s,port=7781,node_id=None):
        s.id=node_id or hashlib.sha1(os.urandom(20)).digest()
        s.port=port;s.routing_table=RoutingTable(s.id);s.storage={};s.protocol=None;s.transport=None;s._pending={};s.public_addr=None
    async def start(s):
        loop=asyncio.get_event_loop();s.transport,s.protocol=await loop.create_datagram_endpoint(lambda:_Proto(s),local_addr=("0.0.0.0",s.port))
    async def stop(s):
        if s.transport:s.transport.close()
    def _make_packet(s,rpc,payload,rid=None):rid=rid or os.urandom(8);return struct.pack("!B8s",rpc,rid)+payload
    def _parse_packet(s,data):return data[0],data[1:9],data[9:]
    async def _handle(s,data,addr):
        try:rt,rid,pl=s._parse_packet(data)
        except:return
        if rt==PING:s.routing_table.add(Peer(pl[:20],addr));s.protocol.send(s._make_packet(PONG,s.id,rid),addr)
        elif rt==PONG:s.routing_table.add(Peer(pl[:20],addr));(s._pending[rid].set_result(pl[:20])if rid in s._pending else None)
        elif rt==FIND_NODE:
            t=pl[:20];s.routing_table.add(Peer(pl[20:40],addr));cl=s.routing_table.closest(t)
            rsp=b"".join(p.id+p.addr[0].encode().ljust(16,b"\x00")+struct.pack("!H",p.addr[1])for p in cl)
            s.protocol.send(s._make_packet(FIND_NODE,rsp,rid),addr)
        elif rt==FIND_VALUE:
            k=pl[:20];s.routing_table.add(Peer(pl[20:40],addr))
            if k in s.storage:v=s.storage[k];rsp=b"\x01"+struct.pack("!I",len(v))+v
            else:rsp=b"\x00"+b"".join(p.id for p in s.routing_table.closest(k))
            s.protocol.send(s._make_packet(FIND_VALUE,rsp,rid),addr)
        elif rt==STORE:k=pl[:20];vl=struct.unpack("!I",pl[20:24])[0];s.storage[k]=pl[24:24+vl];s.protocol.send(s._make_packet(STORE,b"\x01",rid),addr)
    async def ping(s,addr):
        rid=os.urandom(8);fut=asyncio.get_event_loop().create_future();s._pending[rid]=fut
        s.protocol.send(s._make_packet(PING,s.id,rid),addr)
        try:return await asyncio.wait_for(fut,timeout=3.0)
        except asyncio.TimeoutError:return None
        finally:s._pending.pop(rid,None)
    async def store(s,key,value):
        k=hashlib.sha1(key).digest()if len(key)!=20 else key;s.storage[k]=value
        for p in s.routing_table.closest(k):s.protocol.send(s._make_packet(STORE,k+struct.pack("!I",len(value))+value),p.addr)
    async def find_value(s,key):k=hashlib.sha1(key).digest()if len(key)!=20 else key;return s.storage.get(k)
    async def find_node(s,target):return s.routing_table.closest(target)
    async def bootstrap(s,addr):r=await s.ping(addr);return r is not None
    @property
    def node_count(s):return s.routing_table.size
    @property
    def storage_count(s):return len(s.storage)
