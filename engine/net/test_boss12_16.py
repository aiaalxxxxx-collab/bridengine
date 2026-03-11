"""ДАНЖОН 3: NETCORE TEST — python -m engine.net.test_boss12_16"""
import sys,os,hashlib

def main():
    print("\n"+"="*60)
    print("  ⚔️  ДАНЖОН 3: NETCORE — BOSS RUSH TEST  ⚔️")
    print("="*60+"\n")
    ok=0;N=0

    print("💀 BOSS 12: BLOCKPROTO v2")
    from engine.net.protocol import BlockProto,Packet,PacketType,PacketFlags
    bp=BlockProto()

    N+=1;assert bp.type_count>100;print(f"  ✅ {bp.type_count} packet types loaded");ok+=1
    N+=1;pkt=Packet(ptype=PacketType.MSG_TEXT,payload=b"Hello BridEngine!");enc=bp.encode(pkt);dec=bp.decode(enc)
    assert dec.ptype==PacketType.MSG_TEXT and dec.payload==b"Hello BridEngine!";print(f"  ✅ Encode/Decode: {len(enc)}B wire OK");ok+=1
    N+=1;e2=bp.encode(Packet(ptype=PacketType.FILE_CHUNK,payload=b"X"*1000));d2=bp.decode(e2)
    assert d2.payload==b"X"*1000 and len(e2)<1000;print(f"  ✅ Compression: 1000B → {len(e2)}B ({bp.compress_engine})");ok+=1
    N+=1;assert bp.check_rate("peer1");print(f"  ✅ Rate limiter: OK");ok+=1
    N+=1;big=os.urandom(200_000);frags=bp.fragment(Packet(ptype=PacketType.MSG_FILE,payload=big));assert len(frags)>1
    r=None
    for f in frags:
        x=bp.defragment("p1",f)
        if x:r=x
    assert r and r.payload==big;print(f"  ✅ Fragmentation: 200KB → {len(frags)} frags → reassembled OK");ok+=1
    N+=1;bad=bytearray(enc);bad[-1]^=0xFF
    try:bp.decode(bytes(bad));assert False
    except ValueError:pass
    print(f"  ✅ HMAC tamper detection: OK");ok+=1
    N+=1;assert BlockProto.get_priority(PacketType.CALL_OFFER)==0;assert BlockProto.get_priority(PacketType.MSG_TEXT)==1;assert BlockProto.get_priority(PacketType.FILE_CHUNK)==2
    print(f"  ✅ Priority: urgent/normal/bulk OK");ok+=1
    print("  ☠️  BOSS 12 DEFEATED!\n")

    print("💀 BOSS 13: TRANSPORT LAYER")
    from engine.net.transport.base import Transport,TransportType,TransportState,TransportStats
    from engine.net.transport.tcp import TCPTransport
    from engine.net.transport.ble import BLETransport
    from engine.net.transport.wifi_direct import WiFiDirectTransport
    from engine.net.transport.lora import LoRaTransport
    from engine.net.transport.tor import TorTransport
    from engine.net.transport.http_client import HTTPClient,HTTPResponse
    from engine.net.transport.websocket import WebSocketTransport
    from engine.net.transport.dns_resolver import DNSResolver

    N+=1;tcp=TCPTransport();assert tcp.transport_type==TransportType.TCP and tcp.state==TransportState.STOPPED;print(f"  ✅ TCP transport: instantiated");ok+=1
    N+=1;bfrags=BLETransport._fragment(b"A"*500,mtu=100);assert len(bfrags)>1;print(f"  ✅ BLE fragmentation: 500B → {len(bfrags)} frags");ok+=1
    N+=1;assert WiFiDirectTransport().transport_type==TransportType.WIFI_DIRECT;print(f"  ✅ WiFi Direct: instantiated");ok+=1
    N+=1;lr=LoRaTransport();assert lr.mode=="off";print(f"  ✅ LoRa: mode={lr.mode}");ok+=1
    N+=1;assert TorTransport().transport_type==TransportType.TOR;print(f"  ✅ Tor: instantiated");ok+=1
    N+=1;hr=HTTPResponse(status=200,body=b"OK");assert hr.ok and hr.text=="OK";print(f"  ✅ HTTP client + response: OK");ok+=1
    N+=1;wf=WebSocketTransport._build_frame(b"test",opcode=0x1);assert len(wf)>4;print(f"  ✅ WebSocket frame: {len(wf)}B");ok+=1
    N+=1;dq=DNSResolver._build_query("example.com");assert len(dq)>12;print(f"  ✅ DNS query build: {len(dq)}B");ok+=1
    N+=1;st=TransportStats();st.record_tx(100);st.record_rx(200);assert st.tx_packets==1 and st.rx_bytes==200;print(f"  ✅ Transport stats: tx=1 rx_bytes=200");ok+=1
    print("  ☠️  BOSS 13 DEFEATED!\n")

    print("💀 BOSS 14: MESH ROUTER")
    from engine.net.mesh_router import MeshRouter,Route
    pid=b"\x01"*8;router=MeshRouter()
    router.update(pid,Route.WIFI,5.0);router.update(pid,Route.BLE,50.0);router.update(pid,Route.LORA,2000.0)

    N+=1;assert router.best(pid)==Route.WIFI;print(f"  ✅ Best route: wifi (5ms)");ok+=1
    N+=1;av=router.available(pid);assert len(av)==3 and av[0]==Route.WIFI;print(f"  ✅ Available: {[r.label for r in av]}");ok+=1
    N+=1;router.record_success(pid,Route.WIFI);router.record_failure(pid,Route.LORA);rts=router.get_peer_routes(pid);assert rts[0]["route"]=="wifi";print(f"  ✅ Success/fail tracking: OK");ok+=1
    N+=1;router.dtn_store(b"\x02"*8,b"offline-msg");assert router.dtn_queue_size==1;p=router.dtn_pending(b"\x02"*8);assert len(p)==1 and p[0]==b"offline-msg" and router.dtn_queue_size==0;print(f"  ✅ DTN store-carry-forward: OK");ok+=1
    N+=1;ch=router.get_failover_chain(pid);assert len(ch)>0;print(f"  ✅ Failover chain: {len(ch)} routes");ok+=1
    N+=1;router.set_relay_path(b"\x03"*8,[b"\x04"*8,b"\x05"*8]);assert len(router.get_relay_path(b"\x03"*8))==2;print(f"  ✅ Multi-hop relay: 2 hops");ok+=1
    print("  ☠️  BOSS 14 DEFEATED!\n")

    print("💀 BOSS 15: DHT NETWORK")
    from engine.net.dht import KademliaNode,RoutingTable,Peer,K
    rt=RoutingTable(b"\x00"*20)
    for i in range(20):rt.add(Peer(bytes([i])+b"\x00"*19,("127.0.0.1",7781+i)))

    N+=1;assert rt.size==20;print(f"  ✅ Routing table: {rt.size} nodes");ok+=1
    N+=1;cl=rt.closest(b"\x05"+b"\x00"*19,count=3);assert len(cl)==3 and cl[0].id[0]==5;print(f"  ✅ XOR closest: [{cl[0].id[0]},{cl[1].id[0]},{cl[2].id[0]}]");ok+=1
    N+=1;dht=KademliaNode(port=0);assert len(dht.id)==20 and dht.storage_count==0;print(f"  ✅ KademliaNode: id={dht.id.hex()[:16]}...");ok+=1
    N+=1;k=hashlib.sha1(b"test-key").digest();dht.storage[k]=b"test-value";assert dht.storage[k]==b"test-value";print(f"  ✅ Local storage: put/get OK");ok+=1
    N+=1;pd=dht._make_packet(0,b"payload",b"\x01"*8);rt2,ri,pl=dht._parse_packet(pd);assert rt2==0 and pl==b"payload";print(f"  ✅ Packet encode/decode: OK");ok+=1
    print("  ☠️  BOSS 15 DEFEATED!\n")

    print("💀 BOSS 16: CONNECTION POOL")
    from engine.net.pool import ConnectionPool,PooledConnection
    pool=ConnectionPool(max_per_host=6,max_total=50)

    N+=1;assert pool.total_connections==0 and pool.max_per_host==6;print(f"  ✅ Pool: max={pool.max_total} per_host={pool.max_per_host}");ok+=1
    N+=1;ss=pool.get_stats();assert"created"in ss and"reused"in ss;print(f"  ✅ Stats: {list(ss.keys())}");ok+=1
    N+=1;assert pool.idle_connections==0 and pool.active_connections==0;print(f"  ✅ Counters: active=0 idle=0");ok+=1
    print("  ☠️  BOSS 16 DEFEATED!\n")

    print("="*60)
    if ok==N:
        print(f"  ✅ ALL {ok}/{N} TESTS PASSED!\n")
        print("  ☠️☠️☠️☠️☠️ ALL 5 BOSSES DEFEATED! ☠️☠️☠️☠️☠️\n")
        print("  ┌"+"─"*50+"┐")
        print("  │  💀 BOSS 12: BLOCKPROTO v2         — DEFEATED!  │")
        print("  │  💀 BOSS 13: TRANSPORT LAYER       — DEFEATED!  │")
        print("  │  💀 BOSS 14: MESH ROUTER           — DEFEATED!  │")
        print("  │  💀 BOSS 15: DHT NETWORK           — DEFEATED!  │")
        print("  │  💀 BOSS 16: CONNECTION POOL        — DEFEATED!  │")
        print("  └"+"─"*50+"┘\n")
        print("  🏰 ДАНЖОН 3: NETCORE — FULLY CLEARED! 🏰\n")
        print(f"  🔥🔥🔥 БОССОВ УБИТО: 16/40 (40%) 🔥🔥🔥\n")
        print("  ⚡ >>> ДАНЖОН 4: CRYPTO FORGE — РАЗБЛОКИРОВАН! <<< ⚡")
        print("  ⚡ >>> X3DH • Double Ratchet • Sender Key • Sealed <<< ⚡")
    else:print(f"  ❌ FAILED: {ok}/{N}")
    print("="*60)
    return 0 if ok==N else 1

if __name__=="__main__":sys.exit(main())
