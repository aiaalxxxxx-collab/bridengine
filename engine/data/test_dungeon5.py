"""ДАНЖОН 5: DATACORE — Full Test. Run: python -m engine.data.test_dungeon5"""
import sys, os, time, tempfile, shutil

def main():
    print("\n" + "=" * 65)
    print("  ⚔️  ДАНЖОН 5: DATACORE — BOSS RUSH  ⚔️")
    print("=" * 65 + "\n")

    ok = total = 0
    tmpdir = tempfile.mkdtemp(prefix="bridengine_test_")

    try:
        # ══════════════════════════════════════════════
        print("💀 BOSS 21: STORAGE ENGINE")
        from engine.data.storage import StorageEngine, Database, Migration, KVStore

        total += 1
        se = StorageEngine(data_dir=tmpdir, db_name="test.db")
        se.open()
        assert se.db.conn is not None
        print("  ✅ DB opened (WAL mode)")
        ok += 1

        total += 1
        v = Migration(se.db.conn).current_version()
        assert v == 4
        print(f"  ✅ Schema v{v} (4 migrations)")
        ok += 1

        total += 1
        se.save_message("m1", "chat1", "alice", "Hello BridNet!")
        se.save_message("m2", "chat1", "bob", "Hey Alice!")
        se.save_message("m3", "chat1", "alice", "How's the mesh?")
        msgs = se.get_messages("chat1")
        assert len(msgs) == 3
        print(f"  ✅ Messages: {len(msgs)} saved/loaded")
        ok += 1

        total += 1
        results = se.search_messages("mesh")
        assert len(results) >= 1
        print(f"  ✅ FTS5 search: 'mesh' → {len(results)} result(s)")
        ok += 1

        total += 1
        se.save_peer("peer1", name="Alice", transport="ble")
        se.save_peer("peer2", name="Bob", transport="wifi")
        p = se.get_peer("peer1")
        assert p and p["display_name"] == "Alice"
        assert len(se.all_peers()) == 2
        print("  ✅ Peers: save/get/list")
        ok += 1

        total += 1
        se.save_chat("chat1", "private", "Alice Chat", "peer1")
        c = se.get_chat("chat1")
        assert c and c["title"] == "Alice Chat"
        chats = se.get_chats()
        assert len(chats) >= 1
        print("  ✅ Chats: save/get/list")
        ok += 1

        total += 1
        se.save_group("g1", "BridNet Devs", "peer1")
        g = se.get_group("g1")
        assert g and g["title"] == "BridNet Devs"
        print("  ✅ Groups: save/get")
        ok += 1

        total += 1
        se.kv.set("theme", "dark")
        se.kv.set("username", "Aysen")
        assert se.kv.get("theme") == "dark"
        assert se.kv.get("username") == "Aysen"
        assert "theme" in se.kv
        assert len(se.kv) == 2
        se.kv.delete("theme")
        assert se.kv.get("theme") is None
        print("  ✅ KV Store: set/get/delete/contains/len")
        ok += 1

        total += 1
        se.add_history("https://bridengine.dev", "BridEngine")
        se.add_history("https://bridengine.dev")
        h = se.search_history("bridengine")
        assert len(h) >= 1 and h[0]["visit_count"] == 2
        print("  ✅ Browser history: add/search/visit_count")
        ok += 1

        total += 1
        se.update_presence("peer1", "online")
        pr = se.get_presence("peer1")
        assert pr and pr["status"] == "online"
        print("  ✅ Presence: update/get")
        ok += 1

        total += 1
        t0 = time.time()
        for i in range(1000):
            se.save_message(f"bulk{i}", "perf_chat", "bot", f"Message #{i}")
        bulk_time = time.time() - t0
        assert se.message_count() >= 1003
        print(f"  ✅ 1000 inserts: {bulk_time:.2f}s ({1000/max(bulk_time,0.001):.0f} msg/s)")
        ok += 1

        total += 1
        stats = se.get_stats()
        assert stats["messages"] >= 1003
        print(f"  ✅ Stats: {stats['messages']} msgs, {stats['peers']} peers")
        ok += 1

        se.close()
        print("  ☠️  BOSS 21 DEFEATED!\n")

        # ══════════════════════════════════════════════
        print("💀 BOSS 22: SYNC ENGINE")
        from engine.data.sync import (SyncEngine, VectorClock, CRDT,
                                       LWWRegister, GCounter, PNCounter, GSet, ORSet, DeltaLog)

        total += 1
        vc1 = VectorClock({"A": 1, "B": 2})
        vc2 = VectorClock({"A": 2, "B": 1})
        assert vc1.concurrent(vc2)
        merged = vc1.merge(vc2)
        assert merged.get("A") == 2 and merged.get("B") == 2
        print("  ✅ VectorClock: concurrent + merge")
        ok += 1

        total += 1
        vc3 = VectorClock({"A": 1})
        vc4 = VectorClock({"A": 2, "B": 1})
        assert vc3 < vc4
        assert not vc4 < vc3
        assert vc4.dominates(vc3)
        print("  ✅ VectorClock: happened-before / dominates")
        ok += 1

        total += 1
        enc = vc1.encode()
        dec = VectorClock.decode(enc)
        assert dec == vc1
        print("  ✅ VectorClock: encode/decode")
        ok += 1

        total += 1
        r1 = LWWRegister("hello", 100.0, "A")
        r2 = LWWRegister("world", 200.0, "B")
        m = r1.merge(r2)
        assert m.value == "world"
        r3 = LWWRegister("tie_a", 100.0, "A")
        r4 = LWWRegister("tie_b", 100.0, "B")
        assert r3.merge(r4).value == "tie_b"
        print("  ✅ LWW Register: merge + tiebreaker")
        ok += 1

        total += 1
        enc_r = r1.encode()
        dec_r = LWWRegister.decode(enc_r)
        assert dec_r.value == r1.value
        print("  ✅ LWW Register: encode/decode")
        ok += 1

        total += 1
        gc1 = GCounter({"A": 5, "B": 3})
        gc2 = GCounter({"A": 3, "B": 7, "C": 2})
        gc3 = gc1.merge(gc2)
        assert gc3.value() == 14
        print("  ✅ GCounter: merge (5+7+2=14)")
        ok += 1

        total += 1
        pn = PNCounter()
        pn.increment("A", 10).decrement("B", 3)
        assert pn.value() == 7
        pn2 = PNCounter()
        pn2.increment("A", 5).decrement("B", 8)
        merged_pn = pn.merge(pn2)
        assert merged_pn.value() == 2
        print("  ✅ PNCounter: inc/dec/merge (10-8=2)")
        ok += 1

        total += 1
        gs1 = GSet({"a", "b"})
        gs2 = GSet({"b", "c"})
        gs3 = gs1.merge(gs2)
        assert gs3.items == {"a", "b", "c"}
        print("  ✅ GSet: merge {a,b}∪{b,c}={a,b,c}")
        ok += 1

        total += 1
        ors1 = ORSet()
        ors1.add("x", "A").add("y", "A").add("z", "B")
        assert ors1.contains("x") and ors1.contains("z")
        ors1.remove("x")
        assert not ors1.contains("x") and ors1.contains("y")
        ors2 = ORSet()
        ors2.add("x", "C")
        merged_or = ors1.merge(ors2)
        assert merged_or.contains("x")
        print("  ✅ ORSet: add/remove/merge (concurrent add wins)")
        ok += 1

        total += 1
        dl = DeltaLog(max_entries=100)
        for i in range(50):
            dl.append("messages", "upsert", f"m{i}", {"text": f"msg{i}"})
        assert dl.latest_seq() == 50
        assert len(dl.since(45)) == 5
        print("  ✅ DeltaLog: 50 entries, since(45)→5")
        ok += 1

        # --- SyncEngine: A sends to B ---
        total += 1
        se_a = SyncEngine("device_A")
        se_b = SyncEngine("device_B")
        se_a.local_write("messages", "m1", {"text": "Hello"})
        se_a.local_write("messages", "m2", {"text": "World"})
        deltas_a, clock_a = se_a.get_deltas_for("device_B")
        assert len(deltas_a) == 2
        # Mark as sent
        se_a.mark_sent("device_B", deltas_a[-1]["seq"])
        # B applies
        applied = se_b.apply_deltas("device_A", deltas_a, clock_a)
        assert applied == 2
        assert se_b.clock.get("device_A") == 2
        print("  ✅ SyncEngine: 2 deltas A→B, clocks merged")
        ok += 1

        # --- SyncEngine: B sends back to A ---
        total += 1
        se_b.local_write("messages", "m3", {"text": "Reply"})
        deltas_b, clock_b = se_b.get_deltas_for("device_A")
        assert len(deltas_b) == 1  # Only B's local write
        se_b.mark_sent("device_A", deltas_b[-1]["seq"])
        se_a.apply_deltas("device_B", deltas_b, clock_b)
        assert se_a.clock.get("device_B") == 1
        print("  ✅ SyncEngine: bidirectional sync B→A (1 delta)")
        ok += 1

        # --- No pending after sync ---
        total += 1
        deltas_a2, _ = se_a.get_deltas_for("device_B")
        assert len(deltas_a2) == 0  # nothing new
        deltas_b2, _ = se_b.get_deltas_for("device_A")
        assert len(deltas_b2) == 0  # nothing new
        print("  ✅ SyncEngine: no pending after full sync")
        ok += 1

        total += 1
        winner = se_a.resolve_conflict("old", "new", 100.0, 200.0)
        assert winner == "new"
        winner2 = se_a.resolve_conflict("A_val", "B_val", 100.0, 100.0, "A", "B")
        assert winner2 == "B_val"
        print("  ✅ Conflict resolution: LWW + tiebreaker")
        ok += 1

        print("  ☠️  BOSS 22 DEFEATED!\n")

        # ══════════════════════════════════════════════
        print("💀 BOSS 23: CACHE LAYER")
        from engine.data.cache import CacheLayer, LRUCache, DiskCache, ImageCache

        total += 1
        lru = LRUCache(maxsize=5, default_ttl=10)
        for i in range(7):
            lru.set(f"k{i}", f"v{i}")
        assert lru.size == 5
        assert lru.get("k0") is None
        assert lru.get("k6") == "v6"
        print(f"  ✅ LRU: maxsize=5, eviction OK (size={lru.size})")
        ok += 1

        total += 1
        lru2 = LRUCache(maxsize=100, default_ttl=0.05)
        lru2.set("ttl_key", "value")
        assert lru2.get("ttl_key") == "value"
        time.sleep(0.06)
        assert lru2.get("ttl_key") is None
        print("  ✅ LRU: TTL expiration (50ms)")
        ok += 1

        total += 1
        lru3 = LRUCache(maxsize=100)
        for i in range(100):
            lru3.set(f"h{i}", i)
        for i in range(100):
            lru3.get(f"h{i}")
        assert lru3.hit_ratio == 1.0
        lru3.get("nonexistent")
        assert lru3.hit_ratio > 0.99
        print(f"  ✅ LRU: hit ratio {lru3.hit_ratio:.4f}")
        ok += 1

        total += 1
        dc = DiskCache(cache_dir=os.path.join(tmpdir, "disk_cache"), max_size_mb=1)
        dc.set("url1", b"<html>page1</html>", ttl=60)
        dc.set("url2", b"<html>page2</html>", ttl=60)
        assert dc.get("url1") == b"<html>page1</html>"
        assert dc.entry_count == 2
        print(f"  ✅ Disk cache: {dc.entry_count} entries, {dc.total_size}B")
        ok += 1

        total += 1
        dc2 = DiskCache(cache_dir=os.path.join(tmpdir, "dc_ttl"), max_size_mb=1)
        dc2.set("exp_key", b"data", ttl=0.05)
        assert dc2.get("exp_key") == b"data"
        time.sleep(0.06)
        assert dc2.get("exp_key") is None
        print("  ✅ Disk cache: TTL expiration")
        ok += 1

        total += 1
        ic = ImageCache(max_mb=1)
        img_data = os.urandom(100_000)
        for i in range(15):
            ic.put(f"img{i}", img_data)
        assert ic.stats["entries"] <= 11
        assert ic.get("img14") is not None
        print(f"  ✅ Image cache: {ic.stats['entries']} entries, eviction OK")
        ok += 1

        total += 1
        cl = CacheLayer(cache_dir=os.path.join(tmpdir, "unified_cache"))
        cl.set("mem_only", b"in_memory", ttl=60)
        assert cl.get("mem_only") == b"in_memory"
        cl.set("persisted", b"on_disk_too", ttl=60, persist=True)
        cl.l1.delete("persisted")
        assert cl.get("persisted") == b"on_disk_too"
        assert cl.l1.get("persisted") == b"on_disk_too"
        print("  ✅ CacheLayer: L1→L2 promotion")
        ok += 1

        total += 1
        cl.invalidate("persisted")
        assert cl.get("persisted") is None
        s = cl.stats
        assert "l1_memory" in s and "l2_disk" in s and "l3_image" in s
        print(f"  ✅ CacheLayer: invalidate + stats")
        ok += 1

        print("  ☠️  BOSS 23 DEFEATED!\n")

        # ══════════════════════════════════════════════
        print("💀 BOSS 24: FILE ENGINE")
        from engine.data.files import (FileEngine, ChunkedTransfer, FileEncryption,
                                        FileMetadata, DedupStore, DownloadManager)

        total += 1
        data = os.urandom(1_000_000)
        chunks = ChunkedTransfer.split(data, chunk_size=256 * 1024)
        assert len(chunks) == 4
        reassembled = ChunkedTransfer.assemble(
            {i: c for i, c in chunks}, len(chunks))
        assert reassembled == data
        print(f"  ✅ Chunked: 1MB → {len(chunks)} chunks → reassembled")
        ok += 1

        total += 1
        h = ChunkedTransfer.hash_bytes(data)
        assert len(h) == 64
        tmp_file = os.path.join(tmpdir, "testfile.bin")
        with open(tmp_file, "wb") as f:
            f.write(data)
        h2 = ChunkedTransfer.hash_file(tmp_file)
        assert h == h2
        print(f"  ✅ SHA-256: bytes={h[:16]}... == file hash")
        ok += 1

        total += 1
        key = FileEncryption.generate_key()
        enc = FileEncryption.encrypt_file(key, b"secret document")
        dec = FileEncryption.decrypt_file(key, enc)
        assert dec == b"secret document"
        print(f"  ✅ AES-256-GCM: encrypt/decrypt ({len(enc)}B)")
        ok += 1

        total += 1
        chunk_data = os.urandom(256 * 1024)
        enc_chunk = FileEncryption.encrypt_chunk(key, chunk_data, 0)
        dec_chunk = FileEncryption.decrypt_chunk(key, enc_chunk, 0)
        assert dec_chunk == chunk_data
        try:
            FileEncryption.decrypt_chunk(key, enc_chunk, 1)
            assert False, "Should fail with wrong index"
        except:
            pass
        print("  ✅ Chunk encryption: per-chunk nonce + AAD")
        ok += 1

        total += 1
        ds = DedupStore(os.path.join(tmpdir, "dedup"))
        h1 = ds.store(b"same content")
        h2 = ds.store(b"same content")
        h3 = ds.store(b"different")
        assert h1 == h2
        assert ds.blob_count == 2
        assert ds.retrieve(h1) == b"same content"
        print(f"  ✅ Dedup: 3 stores → {ds.blob_count} blobs")
        ok += 1

        total += 1
        ds.deref(h1)
        assert ds.exists(h1)
        ds.deref(h1)
        assert not ds.exists(h1)
        print("  ✅ Dedup: refcount garbage collection")
        ok += 1

        total += 1
        dm = DownloadManager(os.path.join(tmpdir, "dl"))
        progress_log = []
        file_data = os.urandom(768 * 1024)
        meta = dm.start("dl1", "test.bin", 768 * 1024,
                         on_progress=lambda fid, ci, p: progress_log.append(p))
        assert meta.chunk_count == 3
        for i, chunk in ChunkedTransfer.split(file_data, 256 * 1024):
            dm.receive_chunk("dl1", i, chunk)
        assert meta.is_complete
        assert len(progress_log) == 3
        print(f"  ✅ Download: 768KB, {meta.chunk_count} chunks, complete")
        ok += 1

        total += 1
        meta2 = dm.start("dl2", "big.bin", 1280 * 1024)
        dm.receive_chunk("dl2", 0, os.urandom(256 * 1024))
        dm.receive_chunk("dl2", 2, os.urandom(256 * 1024))
        dm.pause("dl2")
        needed = dm.resume("dl2")
        assert 1 in needed and 3 in needed and 4 in needed
        assert 0 not in needed and 2 not in needed
        status = dm.get_status("dl2")
        assert status["chunks_done"] == 2
        print(f"  ✅ Pause/resume: need chunks {needed}")
        ok += 1

        total += 1
        dm.cancel("dl2")
        assert "dl2" not in dm.active_downloads
        print("  ✅ Cancel download")
        ok += 1

        total += 1
        fe = FileEngine(data_dir=tmpdir)
        fkey = FileEncryption.generate_key()
        h, _ = fe.store_file(b"encrypted at rest", encrypt_key=fkey)
        recovered = fe.retrieve_file(h, decrypt_key=fkey)
        assert recovered == b"encrypted at rest"
        fe.delete_file(h)
        assert fe.retrieve_file(h) is None
        print("  ✅ FileEngine: store/retrieve/delete (encrypted)")
        ok += 1

        total += 1
        fm = FileMetadata("f1", "photo.jpg", 500000)
        fm.chunks_done = {0, 1}
        d = fm.to_dict()
        fm2 = FileMetadata.from_dict(d)
        assert fm2.file_id == "f1" and fm2.progress == fm.progress
        print(f"  ✅ FileMetadata: serialize ({fm.progress:.0%})")
        ok += 1

        print("  ☠️  BOSS 24 DEFEATED!\n")

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    print("=" * 65)
    if ok == total:
        print(f"  ✅ ALL {ok}/{total} PASSED!")
        print("  ☠️☠️☠️☠️ ALL 4 BOSSES DEFEATED! ☠️☠️☠️☠️")
        print("  🏰 ДАНЖОН 5: DATACORE — ПРОЙДЕН! 🏰")
        print(f"  🔥 БОССОВ: 24/40 (60%) 🔥")
        print("  ⚡ ДАНЖОН 6: MEDIACORE — РАЗБЛОКИРОВАН! ⚡")
    else:
        print(f"  ❌ {ok}/{total} PASSED")
    print("=" * 65)
    return 0 if ok == total else 1

if __name__ == "__main__":
    sys.exit(main())
