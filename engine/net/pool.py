"""BOSS 16: CONNECTION POOL"""
import asyncio,struct,time
from typing import Dict,Optional

class PooledConnection:
    __slots__=("reader","writer","host","port","created","last_used","in_use")
    def __init__(s,r,w,h,p):s.reader=r;s.writer=w;s.host=h;s.port=p;s.created=time.monotonic();s.last_used=time.monotonic();s.in_use=False
    @property
    def is_alive(s):return s.writer is not None and not s.writer.is_closing()
    @property
    def idle_time(s):return time.monotonic()-s.last_used
    async def close(s):
        if s.writer:
            try:s.writer.close();await s.writer.wait_closed()
            except:pass
            s.writer=None

class ConnectionPool:
    def __init__(s,max_per_host=6,max_total=50,keepalive_interval=30.0,max_idle=300.0):
        s.max_per_host=max_per_host;s.max_total=max_total;s.keepalive_interval=keepalive_interval;s.max_idle=max_idle
        s._pools={};s._total=0;s._stats={"acquired":0,"released":0,"created":0,"reused":0,"evicted":0}
        s._running=False;s._task=None
    async def start(s):s._running=True;s._task=asyncio.create_task(s._maint())
    async def stop(s):
        s._running=False
        if s._task:s._task.cancel()
        for k in list(s._pools):
            for c in s._pools[k]:await c.close()
        s._pools.clear();s._total=0
    async def acquire(s,host,port,timeout=10.0,ssl_context=None):
        key=f"{host}:{port}"
        if key in s._pools:
            for c in s._pools[key]:
                if not c.in_use and c.is_alive:c.in_use=True;c.last_used=time.monotonic();s._stats["reused"]+=1;s._stats["acquired"]+=1;return c
        if len(s._pools.get(key,[]))>=s.max_per_host:await s._evict(key)
        if s._total>=s.max_total:await s._evict_g()
        try:
            r,w=await asyncio.wait_for(asyncio.open_connection(host,port,ssl=ssl_context),timeout=timeout)
            c=PooledConnection(r,w,host,port);c.in_use=True
            if key not in s._pools:s._pools[key]=[]
            s._pools[key].append(c);s._total+=1;s._stats["created"]+=1;s._stats["acquired"]+=1;return c
        except:return None
    def release(s,c):c.in_use=False;c.last_used=time.monotonic();s._stats["released"]+=1
    async def _evict(s,key):
        if key not in s._pools:return
        idle=[c for c in s._pools[key]if not c.in_use]
        if idle:await s._rm(min(idle,key=lambda c:c.last_used))
    async def _evict_g(s):
        ai=[(k,c)for k,cs in s._pools.items()for c in cs if not c.in_use]
        if ai:await s._rm(min(ai,key=lambda x:x[1].last_used)[1])
    async def _rm(s,c):
        key=f"{c.host}:{c.port}"
        if key in s._pools and c in s._pools[key]:s._pools[key].remove(c);(s._pools.pop(key)if not s._pools[key]else None)
        await c.close();s._total=max(0,s._total-1);s._stats["evicted"]+=1
    async def _maint(s):
        while s._running:
            await asyncio.sleep(s.keepalive_interval);rm=[]
            for key in list(s._pools):
                for c in list(s._pools.get(key,[])):
                    if not c.is_alive:rm.append(c)
                    elif not c.in_use and c.idle_time>s.max_idle:rm.append(c)
                    elif not c.in_use and c.is_alive:
                        try:c.writer.write(struct.pack("!I",0));await c.writer.drain()
                        except:rm.append(c)
            for c in rm:await s._rm(c)
    @property
    def total_connections(s):return s._total
    @property
    def active_connections(s):return sum(1 for cs in s._pools.values()for c in cs if c.in_use)
    @property
    def idle_connections(s):return s._total-s.active_connections
    def get_stats(s):return{**s._stats,"total":s._total,"active":s.active_connections,"idle":s.idle_connections,"hosts":len(s._pools)}
