#!/usr/bin/env python3
"""
BridEngine TIER 4 — 100 HARDCORE TESTS
Features #21,22,23,24,25,26,27,28,29,30
"""
import time, os, sys

t0 = time.time()
P, F, E = 0, 0, []

def test(name):
    def dec(fn):
        global P, F
        try:
            fn(); P += 1; print(f"  \u2705 {name}")
        except Exception as e:
            F += 1; E.append(f"{name}: {e}"); print(f"  \u274c {name}: {e}")
    return dec

print("=" * 58)
print("  BRIDENGINE TIER 4 \u2014 100 HARDCORE TESTS")
print("  BLOCK 2: MESH & OFFLINE (#21-30)")
print("=" * 58)

# ═══ #21 ONION ROUTING ═══
print("\n--- #21 MULTI-HOP ONION ROUTING ---")
from engine.net.onion import OnionRouter, OnionNode, OnionState

@test("OR01. Register nodes")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for i in range(5):
        r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    assert r.node_count == 5

@test("OR02. Build 3-hop circuit")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(3)
    assert cid and len(r.get_circuit(cid)) == 3

@test("OR03. Min 3 hops enforced")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(1)  # ask for 1, get 3
    assert cid and len(r.get_circuit(cid)) == 3

@test("OR04. Max 7 hops enforced")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(10): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(99)
    assert cid and len(r.get_circuit(cid)) == 7

@test("OR05. Not enough nodes → None")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    assert r.build_circuit(3) is None and r.state == OnionState.FAILED

@test("OR06. Wrap message creates packet")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(3)
    pkt = r.wrap_message(cid, b"secret message via mesh")
    assert pkt and pkt.layers == 3 and pkt.size > 0

@test("OR07. Packet stats tracked")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(3)
    r.wrap_message(cid, b"test1"); r.wrap_message(cid, b"test2")
    assert r.packets_routed == 2 and r.bytes_routed > 0

@test("OR08. Destroy circuit")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(3)
    assert r.destroy_circuit(cid) and r.circuit_count() == 0

@test("OR09. Circuit fingerprints")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    for _ in range(5): r.register_node(OnionNode(os.urandom(16), os.urandom(32)))
    cid = r.build_circuit(3)
    fps = r.get_circuit_fingerprints(cid)
    assert len(fps) == 3 and all(len(f) == 12 for f in fps)

@test("OR10. Node removal")
def _():
    me = OnionNode(os.urandom(16), os.urandom(32))
    r = OnionRouter(me)
    nid = os.urandom(16)
    r.register_node(OnionNode(nid, os.urandom(32)))
    assert r.remove_node(nid) and r.node_count == 0

# ═══ #22 MESH VOICE ═══
print("\n--- #22 MESH VOICE CALLS ---")
from engine.media.voice import MeshVoice, VoiceCodec, CallState, VoiceFrame

@test("MV01. Initiate call")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16))
    assert cid and mv.get_call_info(cid).state == CallState.RINGING

@test("MV02. Accept → ACTIVE")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16))
    assert mv.accept_call(cid) and mv.active_call.state == CallState.ACTIVE

@test("MV03. Reject call")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16))
    assert mv.reject_call(cid) and mv.get_call_info(cid).state == CallState.ENDED

@test("MV04. Encode frame")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16), VoiceCodec.CODEC2_1200)
    mv.accept_call(cid)
    frame = mv.encode_frame(os.urandom(320))
    assert frame and frame.codec == VoiceCodec.CODEC2_1200 and len(frame.data) == 6

@test("MV05. Mute blocks encoding")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16)); mv.accept_call(cid)
    mv.mute()
    assert mv.encode_frame(os.urandom(320)) is None and mv.is_muted

@test("MV06. Hold and resume")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16)); mv.accept_call(cid)
    assert mv.hold(cid) and mv.get_call_info(cid).state == CallState.HOLD
    assert mv.resume(cid) and mv.get_call_info(cid).state == CallState.ACTIVE

@test("MV07. End call")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16)); mv.accept_call(cid)
    assert mv.end_call() and not mv.is_in_call

@test("MV08. Jitter buffer decode")
def _():
    mv = MeshVoice(os.urandom(16))
    cid = mv.initiate_call(os.urandom(16)); mv.accept_call(cid)
    # Fill jitter buffer
    for i in range(6):
        frame = VoiceFrame(data=os.urandom(6), codec=VoiceCodec.CODEC2_1200, sequence=i)
        result = mv.decode_frame(frame)
    assert result is not None and len(result) == 320

@test("MV09. Codec selection by bandwidth")
def _():
    mv = MeshVoice(os.urandom(16))
    assert mv.select_codec(500) == VoiceCodec.CODEC2_700
    assert mv.select_codec(1500) == VoiceCodec.CODEC2_1200
    assert mv.select_codec(100000) == VoiceCodec.PCM_8K

@test("MV10. Call count + volume")
def _():
    mv = MeshVoice(os.urandom(16))
    mv.initiate_call(os.urandom(16)); mv.initiate_call(os.urandom(16))
    assert mv.call_count() == 2
    mv.set_volume(1.5)
    assert mv.volume == 1.5

# ═══ #23 MESH VIDEO ═══
print("\n--- #23 MESH VIDEO ---")
from engine.media.video import MeshVideo, VideoQuality, VideoState

@test("VD01. Enable video")
def _():
    v = MeshVideo("call123")
    v.enable(VideoQuality.ULTRA_LOW)
    assert v.is_enabled and v.state == VideoState.SENDING

@test("VD02. Resolution correct")
def _():
    v = MeshVideo("c"); v.enable(VideoQuality.ULTRA_LOW)
    assert v.resolution == (160, 120)

@test("VD03. Encode frame")
def _():
    v = MeshVideo("c"); v.enable()
    frame = v.encode_frame(os.urandom(160*120*3))
    assert frame and frame.width == 160 and frame.height == 120

@test("VD04. First frame is keyframe")
def _():
    v = MeshVideo("c"); v.enable()
    assert v.encode_frame(os.urandom(100)).keyframe

@test("VD05. Decode produces pixels")
def _():
    v = MeshVideo("c"); v.enable()
    frame = v.encode_frame(os.urandom(100))
    pixels = v.decode_frame(frame)
    assert pixels and len(pixels) == 160 * 120 * 3

@test("VD06. Disabled → no encode")
def _():
    v = MeshVideo("c")
    assert v.encode_frame(os.urandom(100)) is None

@test("VD07. Stats tracked")
def _():
    v = MeshVideo("c"); v.enable()
    for _ in range(5): v.encode_frame(os.urandom(100))
    assert v.stats.frames_sent == 5 and v.stats.bytes_sent > 0

@test("VD08. Quality adaptation")
def _():
    v = MeshVideo("c"); v.enable()
    v.adapt_quality(5000)
    assert v.quality == VideoQuality.ULTRA_LOW
    v.adapt_quality(100000)
    assert v.quality == VideoQuality.MEDIUM

@test("VD09. Bandwidth estimate")
def _():
    v = MeshVideo("c"); v.enable()
    assert v.get_bandwidth_estimate() > 0

@test("VD10. Disable resets state")
def _():
    v = MeshVideo("c"); v.enable()
    v.disable()
    assert not v.is_enabled and v.state == VideoState.OFF

# ═══ #24 STORE-AND-FORWARD DTN ═══
print("\n--- #24 STORE-AND-FORWARD DTN ---")
from engine.net.dtn_store import DTNStore, DTNBundle, DTNPriority

@test("SF01. Create bundle")
def _():
    s = DTNStore(b"nodeA")
    b = s.create_bundle(b"nodeB", b"hello mesh")
    assert b and b.source == b"nodeA" and s.bundle_count == 1

@test("SF02. Store + retrieve")
def _():
    s = DTNStore(b"nodeA")
    b = s.create_bundle(b"nodeB", b"data")
    assert s.get(b.bundle_id).payload == b"data"

@test("SF03. Deliver to peer")
def _():
    s = DTNStore(b"nodeA")
    s.create_bundle(b"nodeB", b"msg1"); s.create_bundle(b"nodeB", b"msg2")
    delivered = s.check_delivery(b"nodeB")
    assert len(delivered) == 2 and s.total_delivered == 2

@test("SF04. No duplicate store")
def _():
    s = DTNStore(b"nodeA")
    b = DTNBundle("fixed_id", b"a", b"b", b"data")
    assert s.store(b) and not s.store(b)

@test("SF05. TTL 0 → expired immediately")
def _():
    s = DTNStore(b"nodeA")
    b = DTNBundle("exp", b"a", b"b", b"data", ttl_hours=0.0, created=time.time()-1)
    assert not s.store(b)

@test("SF06. Forward increments hops")
def _():
    s = DTNStore(b"nodeA")
    bundle = s.create_bundle(b"nodeB", b"fw test")
    s.forward(bundle.bundle_id)
    assert s.get(bundle.bundle_id).hop_count == 1

@test("SF07. Priority sorting")
def _():
    s = DTNStore(b"nodeA")
    s.create_bundle(b"x", b"low", priority=DTNPriority.LOW)
    s.create_bundle(b"x", b"high", priority=DTNPriority.EMERGENCY)
    bundles = s.get_forwardable()
    assert bundles[0].priority == DTNPriority.EMERGENCY

@test("SF08. Cleanup expired")
def _():
    s = DTNStore(b"nodeA")
    b = DTNBundle("old", b"a", b"b", b"data", ttl_hours=0.001, created=time.time()-100)
    s._bundles["old"] = b  # force store
    assert s.cleanup_expired() == 1

@test("SF09. Bundle count limit → eviction")
def _():
    s = DTNStore(b"n", max_bundles=3)
    for i in range(5): s.create_bundle(b"x", f"msg{i}".encode())
    assert s.bundle_count <= 3

@test("SF10. Stats correct")
def _():
    s = DTNStore(b"n")
    s.create_bundle(b"x", b"hello")
    stats = s.stats()
    assert stats['bundles'] == 1 and stats['stored'] == 1

# ═══ #25 MESH TORRENT ═══
print("\n--- #25 MESH FILE TORRENT ---")
from engine.net.torrent import MeshTorrent, TorrentState

@test("MT01. Create torrent from file")
def _():
    t = MeshTorrent(b"node1")
    data = os.urandom(10000)
    meta = t.create_torrent("test.bin", data, chunk_size=1024)
    assert meta.total_chunks == 10 and t.torrent_count == 1

@test("MT02. Get chunk")
def _():
    t = MeshTorrent(b"n")
    meta = t.create_torrent("f.bin", b"A" * 4096, chunk_size=1024)
    chunk = t.get_chunk(meta.file_hash, 0)
    assert chunk and chunk.size == 1024

@test("MT03. Download + add chunks")
def _():
    seeder = MeshTorrent(b"seeder")
    meta = seeder.create_torrent("f.bin", b"X" * 2048, chunk_size=1024)
    downloader = MeshTorrent(b"dl")
    downloader.start_download(meta)
    for i in range(meta.total_chunks):
        chunk = seeder.get_chunk(meta.file_hash, i)
        assert downloader.add_chunk(meta.file_hash, chunk)
    assert downloader.is_complete(meta.file_hash)

@test("MT04. Assemble file")
def _():
    original = os.urandom(5000)
    seeder = MeshTorrent(b"s")
    meta = seeder.create_torrent("data.bin", original, chunk_size=1024)
    dl = MeshTorrent(b"d"); dl.start_download(meta)
    for i in range(meta.total_chunks):
        dl.add_chunk(meta.file_hash, seeder.get_chunk(meta.file_hash, i))
    assert dl.assemble(meta.file_hash) == original

@test("MT05. Bad chunk hash rejected")
def _():
    from engine.net.torrent import FileChunk
    t = MeshTorrent(b"n")
    meta = t.create_torrent("f.bin", b"data" * 100, chunk_size=100)
    dl = MeshTorrent(b"d"); dl.start_download(meta)
    fake = FileChunk(index=0, data=b"wrong data")
    assert not dl.add_chunk(meta.file_hash, fake)

@test("MT06. Progress tracking")
def _():
    seeder = MeshTorrent(b"s")
    meta = seeder.create_torrent("f.bin", b"X" * 4096, chunk_size=1024)
    dl = MeshTorrent(b"d"); dl.start_download(meta)
    dl.add_chunk(meta.file_hash, seeder.get_chunk(meta.file_hash, 0))
    assert dl.progress(meta.file_hash) == 0.25

@test("MT07. Get missing chunks")
def _():
    seeder = MeshTorrent(b"s")
    meta = seeder.create_torrent("f.bin", b"X" * 4096, chunk_size=1024)
    dl = MeshTorrent(b"d"); dl.start_download(meta)
    dl.add_chunk(meta.file_hash, seeder.get_chunk(meta.file_hash, 0))
    missing = dl.get_missing(meta.file_hash)
    assert missing == [1, 2, 3]

@test("MT08. Pause / resume")
def _():
    t = MeshTorrent(b"n")
    meta = t.create_torrent("f.bin", b"data")
    t.pause(meta.file_hash)
    assert t.get_state(meta.file_hash) == TorrentState.PAUSED

@test("MT09. Upload/download bytes tracked")
def _():
    seeder = MeshTorrent(b"s")
    meta = seeder.create_torrent("f.bin", b"X" * 1024, chunk_size=512)
    seeder.get_chunk(meta.file_hash, 0)
    assert seeder.uploaded_bytes == 512

@test("MT10. Remove torrent")
def _():
    t = MeshTorrent(b"n")
    meta = t.create_torrent("f.bin", b"data")
    assert t.remove_torrent(meta.file_hash) and t.torrent_count == 0

# ═══ #26 OFFLINE MAPS ═══
print("\n--- #26 OFFLINE MAPS ---")
from engine.data.maps import OfflineMaps, MapTile, GeoRect

@test("OM01. Store tile")
def _():
    m = OfflineMaps()
    m.store_tile(MapTile(x=10, y=20, zoom=15, data=os.urandom(1024)))
    assert m.tile_count == 1

@test("OM02. Retrieve tile")
def _():
    m = OfflineMaps()
    m.store_tile(MapTile(x=5, y=8, zoom=12, data=b"tile_data"))
    t = m.get_tile(12, 5, 8)
    assert t and t.data == b"tile_data"

@test("OM03. Lat/lon → tile coords")
def _():
    x, y = OfflineMaps.lat_lon_to_tile(62.0355, 129.6755, 15)
    assert x > 0 and y > 0

@test("OM04. Tile → lat/lon roundtrip")
def _():
    x, y = OfflineMaps.lat_lon_to_tile(55.0, 37.0, 10)
    lat, lon = OfflineMaps.tile_to_lat_lon(x, y, 10)
    assert abs(lat - 55.0) < 1.0 and abs(lon - 37.0) < 1.0

@test("OM05. Define region")
def _():
    m = OfflineMaps()
    r = GeoRect(62.0, 129.5, 62.1, 129.8)
    m.define_region("yakutsk", r)
    assert m.get_region("yakutsk") == r

@test("OM06. GeoRect contains")
def _():
    r = GeoRect(55.0, 37.0, 56.0, 38.0)
    assert r.contains(55.5, 37.5) and not r.contains(60.0, 37.5)

@test("OM07. Cache size tracked")
def _():
    m = OfflineMaps()
    m.store_tile(MapTile(x=0, y=0, zoom=1, data=os.urandom(2048)))
    assert m.cache_size == 2048

@test("OM08. Tiles needed for area")
def _():
    m = OfflineMaps()
    r = GeoRect(62.0, 129.6, 62.1, 129.8)
    n = m.tiles_needed(r, 15)
    assert n > 0

@test("OM09. Has coverage check")
def _():
    m = OfflineMaps()
    x, y = m.lat_lon_to_tile(62.0355, 129.6755, 15)
    m.store_tile(MapTile(x=x, y=y, zoom=15, data=b"data"))
    assert m.has_coverage(62.0355, 129.6755, 15)

@test("OM10. Clear cache")
def _():
    m = OfflineMaps()
    m.store_tile(MapTile(x=0, y=0, zoom=1, data=b"x" * 100))
    m.clear_cache()
    assert m.tile_count == 0 and m.cache_size == 0

# ═══ #27 OFFLINE WIKIPEDIA ═══
print("\n--- #27 OFFLINE WIKIPEDIA ---")
from engine.data.wiki import OfflineWiki

@test("OW01. Add article")
def _():
    w = OfflineWiki()
    a = w.add_article("Yakutsk", "Yakutsk is the capital of the Sakha Republic in Russia.")
    assert a.word_count > 5 and w.article_count == 1

@test("OW02. Get article")
def _():
    w = OfflineWiki()
    w.add_article("Python", "Python is a programming language.")
    assert w.get("Python").title == "Python"

@test("OW03. Case-insensitive lookup")
def _():
    w = OfflineWiki()
    w.add_article("BridEngine", "A decentralized messenger.")
    assert w.get("bridengine") is not None

@test("OW04. Search by keyword")
def _():
    w = OfflineWiki()
    w.add_article("Mesh Networking", "Mesh networking is a decentralized topology.")
    w.add_article("TCP/IP", "TCP is a protocol for internet communication.")
    results = w.search("mesh decentralized")
    assert len(results) >= 1 and results[0].title == "Mesh Networking"

@test("OW05. Categories")
def _():
    w = OfflineWiki()
    w.add_article("AES", "Advanced Encryption Standard.", categories=["Crypto"])
    w.add_article("RSA", "Public key cryptography.", categories=["Crypto"])
    assert len(w.get_by_category("Crypto")) == 2

@test("OW06. Compression works")
def _():
    w = OfflineWiki()
    content = "A" * 10000
    w.add_article("Test", content)
    assert w.compression_ratio < 0.5  # should compress well

@test("OW07. Decompress matches")
def _():
    w = OfflineWiki()
    w.add_article("Hello", "Hello world from BridEngine!")
    assert w.decompress("Hello") == "Hello world from BridEngine!"

@test("OW08. Delete article")
def _():
    w = OfflineWiki()
    w.add_article("Temp", "temp data"); w.delete("Temp")
    assert w.article_count == 0

@test("OW09. Random article")
def _():
    w = OfflineWiki()
    w.add_article("A", "a"); w.add_article("B", "b")
    assert w.random_article() is not None

@test("OW10. Stats correct")
def _():
    w = OfflineWiki()
    w.add_article("X", "data" * 100, categories=["Test"])
    s = w.stats()
    assert s['articles'] == 1 and s['categories'] == 1

# ═══ #28 EMERGENCY BROADCAST ═══
print("\n--- #28 EMERGENCY BROADCAST ---")
from engine.net.emergency import EmergencySystem, EmergencyType, BroadcastPriority

@test("EB01. Send SOS")
def _():
    e = EmergencySystem(b"node1")
    b = e.broadcast("HELP! Building collapsed!", EmergencyType.SOS)
    assert b and e.sos_active and e.sent_count == 1

@test("EB02. Receive broadcast")
def _():
    e1 = EmergencySystem(b"n1"); e2 = EmergencySystem(b"n2")
    b = e1.broadcast("Fire!", EmergencyType.FIRE)
    assert e2.receive(b) and e2.received_count == 1

@test("EB03. No duplicate receive")
def _():
    e1 = EmergencySystem(b"n1"); e2 = EmergencySystem(b"n2")
    b = e1.broadcast("Flood!", EmergencyType.FLOOD)
    e2.receive(b)
    assert not e2.receive(b)

@test("EB04. Relay increments hop")
def _():
    e = EmergencySystem(b"n1")
    b = e.broadcast("EQ!", EmergencyType.EARTHQUAKE)
    relayed = e.relay(b.broadcast_id)
    assert relayed and relayed.hop_count == 1

@test("EB05. Ack works")
def _():
    e = EmergencySystem(b"n1")
    b = e.broadcast("Medical!", EmergencyType.MEDICAL)
    e.ack(b.broadcast_id); e.ack(b.broadcast_id)
    assert b.acks == 2

@test("EB06. Callback fires")
def _():
    alerts = []
    e = EmergencySystem(b"n1")
    e.on_emergency(lambda b: alerts.append(b))
    e.broadcast("Test!", EmergencyType.CUSTOM)
    assert len(alerts) == 1

@test("EB07. Cancel SOS")
def _():
    e = EmergencySystem(b"n1")
    e.broadcast("SOS!", EmergencyType.SOS)
    e.cancel_sos()
    assert not e.sos_active

@test("EB08. Filter by type")
def _():
    e = EmergencySystem(b"n1")
    e.broadcast("Fire!", EmergencyType.FIRE)
    e.broadcast("Flood!", EmergencyType.FLOOD)
    fires = e.get_active(EmergencyType.FIRE)
    assert len(fires) == 1

@test("EB09. Location attached")
def _():
    e = EmergencySystem(b"n1")
    b = e.broadcast("Help!", lat=62.035, lon=129.675)
    assert b.has_location

@test("EB10. Get nearby")
def _():
    e = EmergencySystem(b"n1")
    e.broadcast("Help!", lat=62.035, lon=129.675)
    nearby = e.get_nearby(62.036, 129.676, radius_km=5.0)
    assert len(nearby) == 1

# ═══ #29 SIGNAL MAP ═══
print("\n--- #29 MESH SIGNAL MAP ---")
from engine.net.signal_map import SignalMap, SignalReading

@test("SM01. Add reading")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"peer1", rssi=-65.0, lat=62.0, lon=129.6))
    assert sm.node_count == 1

@test("SM02. Get node position")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"p1", rssi=-50.0, lat=62.0, lon=129.6))
    node = sm.get_node(b"p1")
    assert node and abs(node.avg_rssi - (-50.0)) < 0.1

@test("SM03. Multiple readings → avg RSSI")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"p1", rssi=-60.0, lat=62.0, lon=129.6))
    sm.add_reading(SignalReading(b"p1", rssi=-80.0, lat=62.0, lon=129.6))
    assert abs(sm.get_node(b"p1").avg_rssi - (-70.0)) < 0.1

@test("SM04. Signal quality levels")
def _():
    r1 = SignalReading(b"p1", rssi=-40.0)
    r2 = SignalReading(b"p2", rssi=-90.0)
    assert r1.quality == "excellent" and r2.quality == "weak"

@test("SM05. Distance estimate")
def _():
    r = SignalReading(b"p1", rssi=-70.0)
    assert r.distance_estimate_m > 0

@test("SM06. Get all nodes")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"a", rssi=-50.0)); sm.add_reading(SignalReading(b"b", rssi=-60.0))
    assert len(sm.get_all_nodes()) == 2

@test("SM07. Strongest / weakest")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"strong", rssi=-30.0))
    sm.add_reading(SignalReading(b"weak", rssi=-90.0))
    assert sm.strongest_node().node_id == b"strong"
    assert sm.weakest_node().node_id == b"weak"

@test("SM08. Coverage grid")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"p1", rssi=-50.0, lat=62.001, lon=129.001))
    assert sm.coverage_area > 0

@test("SM09. Total readings")
def _():
    sm = SignalMap(b"me")
    for i in range(10):
        sm.add_reading(SignalReading(b"p1", rssi=-60.0))
    assert sm.total_readings == 10

@test("SM10. Stats dict")
def _():
    sm = SignalMap(b"me")
    sm.add_reading(SignalReading(b"p1", rssi=-50.0))
    s = sm.stats()
    assert s['nodes'] == 1

# ═══ #30 RELAY REWARDS ═══
print("\n--- #30 AUTO-RELAY INCENTIVES ---")
from engine.net.relay_rewards import RelayRewards, RewardType

@test("RR01. Initial balance zero")
def _():
    rr = RelayRewards(b"me")
    assert rr.balance == 0.0 and rr.level == 1

@test("RR02. Earn from relay")
def _():
    rr = RelayRewards(b"me")
    reward = rr.record_relay(1024)
    assert reward.amount > 0 and rr.balance > 0

@test("RR03. Emergency relay pays more")
def _():
    rr = RelayRewards(b"me")
    r_normal = rr.record_relay(1024, is_emergency=False)
    rr2 = RelayRewards(b"me2")
    r_emerg = rr2.record_relay(1024, is_emergency=True)
    assert r_emerg.amount > r_normal.amount

@test("RR04. Store reward")
def _():
    rr = RelayRewards(b"me")
    r = rr.record_store(4096, hours_stored=24.0)
    assert r.reward_type == RewardType.STORE and r.amount > 0

@test("RR05. Uptime reward")
def _():
    rr = RelayRewards(b"me")
    r = rr.record_uptime(100.0)
    assert r.amount > 0

@test("RR06. Level progression")
def _():
    rr = RelayRewards(b"me")
    for _ in range(200): rr.record_relay(1024 * 1024)  # big relays
    assert rr.level >= 2

@test("RR07. Level name")
def _():
    rr = RelayRewards(b"me")
    assert rr.level_name == "Relay Rookie"

@test("RR08. Ledger tracked")
def _():
    rr = RelayRewards(b"me")
    rr.record_relay(100); rr.record_relay(200)
    assert len(rr.get_ledger()) == 2

@test("RR09. Peer registration")
def _():
    rr = RelayRewards(b"me")
    rr.register_peer(b"peer1"); rr.register_peer(b"peer2")
    assert rr.peer_count == 2

@test("RR10. Leaderboard")
def _():
    rr = RelayRewards(b"me")
    rr.record_relay(1024)
    rr.register_peer(b"peer1")
    board = rr.leaderboard()
    assert len(board) == 2 and board[0].total_earned > 0

# ═══ REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 58)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E: print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/100 TESTS PASSED in {dt:.2f}s")
    print(f"  \u26a1 BRIDENGINE TIER 4 \u2014 BLOCK 2 (MESH) COMPLETE!")
print("=" * 58)
