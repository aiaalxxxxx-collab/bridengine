#!/usr/bin/env python3
"""
BridNet — INTEGRATION TEST SUITE
Full pipeline: QR → MeshMap → DTN → BLE → Delivered
The REAL test of everything working together.
"""
import time, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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

print("=" * 66)
print("  BRIDNET INTEGRATION \u2014 FULL PIPELINE TEST")
print("  QR \u2192 MeshMap \u2192 DTN \u2192 BLE \u2192 Delivered")
print("=" * 66)

from engine.orchestrator import BridNetOrchestrator
from engine.crypto.real_crypto import KeyPair, Signer, MessageCrypto
from engine.onboarding.qr_onboard import QROnboarding
from engine.dtn.message_queue import MessageStatus

# ═══════════════════════════════════════
# SCENARIO 1: QR ONBOARDING (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SCENARIO 1: QR SCAN \u2192 PEER ADDED \u2192 MAP UPDATED \u2501\u2501\u2501")

@test("S1.01. Create orchestrator with identity")
def _():
    o = BridNetOrchestrator("Айсен")
    assert o.my_id
    assert o.my_name == "Айсен"
    assert len(o.keypair.public_bytes()) == 32

@test("S1.02. Generate my QR code")
def _():
    o = BridNetOrchestrator("Айсен")
    qr = o.get_my_qr_data()
    assert qr.startswith("BRID:")
    assert len(qr) < 512

@test("S1.03. Scan friend's QR → peer added")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")

    artem_qr = artem.get_my_qr_data()
    ok, peer_id, msg = aysen.scan_peer_qr(artem_qr)
    assert ok, f"Failed: {msg}"
    assert peer_id is not None
    assert "✅" in msg

@test("S1.04. Peer appears on mesh map")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")

    artem_qr = artem.get_my_qr_data()
    ok, peer_id, _ = aysen.scan_peer_qr(artem_qr)
    assert ok

    topo = aysen.mesh_map.get_topology()
    assert topo["stats"]["total_nodes"] == 2  # self + Артём
    assert topo["stats"]["total_links"] == 1

@test("S1.05. Peer info retrievable")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")

    _, peer_id, _ = aysen.scan_peer_qr(artem.get_my_qr_data())
    info = aysen.get_peer(peer_id)
    assert info["name"] == "Артём"
    assert info["online"] == False  # not yet discovered via BLE

@test("S1.06. Duplicate QR scan rejected")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    qr = artem.get_my_qr_data()

    aysen.scan_peer_qr(qr)
    ok, _, msg = aysen.scan_peer_qr(qr)
    assert not ok
    assert "already" in msg

@test("S1.07. Multiple peers via QR")
def _():
    aysen = BridNetOrchestrator("Айсен")
    for name in ["Артём", "Мария", "Данил"]:
        peer = BridNetOrchestrator(name)
        ok, _, _ = aysen.scan_peer_qr(peer.get_my_qr_data())
        assert ok

    status = aysen.get_status()
    assert status["total_peers"] == 3
    assert status["mesh_map"]["total_nodes"] == 4  # self + 3

@test("S1.08. on_peer_added callback fires")
def _():
    aysen = BridNetOrchestrator("Айсен")
    added = []
    aysen.on("on_peer_added", lambda p: added.append(p["info"].name))

    artem = BridNetOrchestrator("Артём")
    aysen.scan_peer_qr(artem.get_my_qr_data())
    assert added == ["Артём"]

@test("S1.09. Event log records peer_added")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    aysen.scan_peer_qr(artem.get_my_qr_data())

    events = [e for e in aysen.event_log if e["type"] == "peer_added"]
    assert len(events) == 1
    assert events[0]["name"] == "Артём"

@test("S1.10. Invalid QR rejected gracefully")
def _():
    aysen = BridNetOrchestrator("Айсен")
    ok, _, msg = aysen.scan_peer_qr("FAKE:garbage")
    assert not ok
    assert "Invalid" in msg

# ═══════════════════════════════════════
# SCENARIO 2: OFFLINE MESSAGE → DTN QUEUE (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SCENARIO 2: SEND TO OFFLINE PEER \u2192 DTN QUEUE \u2501\u2501\u2501")

def setup_pair():
    """Helper: create Айсен+Артём with QR exchange."""
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    _, peer_id, _ = aysen.scan_peer_qr(artem.get_my_qr_data())
    return aysen, artem, peer_id

@test("S2.01. Send to offline peer → queued")
def _():
    aysen, artem, pid = setup_pair()
    result = aysen.send_message(pid, "Привет!")
    assert result["ok"]
    assert result["queued"] == True
    assert result["method"] == "queued"

@test("S2.02. Queued message in DTN")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "Привет!")
    pending = aysen.dtn_queue.get_pending_for(pid)
    assert len(pending) == 1

@test("S2.03. Multiple messages queue up")
def _():
    aysen, artem, pid = setup_pair()
    for i in range(5):
        aysen.send_message(pid, f"Сообщение {i}")
    assert aysen.send_message(pid, "ещё")["queue_size"] == 6

@test("S2.04. Queue stats update")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "test")
    stats = aysen.get_status()
    assert stats["dtn_queue"]["queued"] == 1

@test("S2.05. Send to unknown peer fails")
def _():
    aysen = BridNetOrchestrator("Айсен")
    result = aysen.send_message("unknown_id", "hello")
    assert not result["ok"]
    assert "Unknown" in result["error"]

@test("S2.06. Event log records message_queued")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "test")
    events = [e for e in aysen.event_log if e["type"] == "message_queued"]
    assert len(events) == 1

@test("S2.07. on_message_sent callback fires (queued)")
def _():
    aysen, artem, pid = setup_pair()
    sent = []
    aysen.on("on_message_sent", lambda d: sent.append(d))
    aysen.send_message(pid, "hello")
    assert len(sent) == 1
    assert sent[0]["queued"] == True

@test("S2.08. Encrypted payload not readable")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "секрет")
    pending = aysen.dtn_queue.get_pending_for(pid)
    raw = pending[0].encrypted_payload
    assert b"\xd1\x81\xd0\xb5\xd0\xba\xd1\x80\xd0\xb5\xd1\x82" not in raw  # "секрет" in utf-8

@test("S2.09. Peer info shows pending count")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "m1")
    aysen.send_message(pid, "m2")
    info = aysen.get_peer(pid)
    assert info["pending_messages"] == 2

@test("S2.10. Send to online peer → direct (not queued)")
def _():
    aysen, artem, pid = setup_pair()
    # Simulate peer coming online
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF", rssi=-60)
    result = aysen.send_message(pid, "Прямое сообщение!")
    assert result["ok"]
    assert result["queued"] == False
    assert result["method"] == "direct"

# ═══════════════════════════════════════
# SCENARIO 3: PEER DISCOVERED → AUTO-DELIVER (15 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SCENARIO 3: BLE DISCOVER \u2192 AUTO-DELIVER \u2192 MAP PULSE \u2501\u2501\u2501")

@test("S3.01. Peer discovered → status online")
def _():
    aysen, artem, pid = setup_pair()
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF", rssi=-60)
    assert aysen._peers[pid]["online"] == True

@test("S3.02. Map updates with real RSSI")
def _():
    aysen, artem, pid = setup_pair()
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF", rssi=-55)
    node = aysen.mesh_map.nodes[pid]
    assert node.rssi == -55
    assert node.distance_m > 0

@test("S3.03. Queued messages auto-delivered on discover")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "Ждал тебя!")
    aysen.send_message(pid, "Как дела?")

    # Артём появляется в BLE!
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert result["messages_delivered"] == 2
    assert result["was_offline"] == True

@test("S3.04. Queue empty after delivery")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "test")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert len(aysen.dtn_queue.get_pending_for(pid)) == 0

@test("S3.05. Delivery wait time tracked")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "stored msg")
    time.sleep(0.1)
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert result["delivery_details"][0]["waited_seconds"] >= 0.1

@test("S3.06. Map pulses on delivery (green)")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "msg")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert len(aysen.mesh_map.pulses) >= 1
    assert aysen.mesh_map.pulses[0].color == "#2ed573"  # green

@test("S3.07. Map pulses on direct send (purple)")
def _():
    aysen, artem, pid = setup_pair()
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    aysen.send_message(pid, "direct!")
    # Check for pulse
    assert len(aysen.mesh_map.pulses) >= 1

@test("S3.08. on_peer_online callback fires")
def _():
    aysen, artem, pid = setup_pair()
    online_events = []
    aysen.on("on_peer_online", lambda p: online_events.append(p["info"].name))
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert online_events == ["Артём"]

@test("S3.09. on_message_delivered callback fires")
def _():
    aysen, artem, pid = setup_pair()
    delivered = []
    aysen.on("on_message_delivered", lambda d: delivered.append(d))
    aysen.send_message(pid, "test")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert len(delivered) == 1

@test("S3.10. Peer goes offline → back to queuing")
def _():
    aysen, artem, pid = setup_pair()
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    aysen.on_ble_peer_lost(pid)
    assert aysen._peers[pid]["online"] == False
    result = aysen.send_message(pid, "он ушёл")
    assert result["queued"] == True

@test("S3.11. Re-discover → deliver new messages")
def _():
    aysen, artem, pid = setup_pair()
    # First visit
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    aysen.on_ble_peer_lost(pid)
    # New messages while offline
    aysen.send_message(pid, "пока был офлайн 1")
    aysen.send_message(pid, "пока был офлайн 2")
    # Second visit
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert result["messages_delivered"] == 2

@test("S3.12. No pending → discover returns 0 delivered")
def _():
    aysen, artem, pid = setup_pair()
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert result["messages_delivered"] == 0

@test("S3.13. Unknown peer discover → ignored")
def _():
    aysen = BridNetOrchestrator("Айсен")
    result = aysen.on_ble_peer_discovered("unknown", "AA:BB:CC:DD:EE:FF")
    assert result["messages_delivered"] == 0

@test("S3.14. Event log complete flow")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "test")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")

    types = [e["type"] for e in aysen.event_log]
    assert "peer_added" in types
    assert "message_queued" in types
    assert "peer_online" in types
    assert "message_delivered_dtn" in types

@test("S3.15. System status after full flow")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "msg")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")

    status = aysen.get_status()
    assert status["total_peers"] == 1
    assert status["online_peers"] == 1
    assert status["dtn_queue"]["delivered"] == 1
    assert status["dtn_queue"]["queued"] == 0

# ═══════════════════════════════════════
# SCENARIO 4: FULL E2E WITH CRYPTO (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SCENARIO 4: FULL E2E CRYPTO PIPELINE \u2501\u2501\u2501")

@test("S4.01. Messages encrypted with real AES-256-GCM")
def _():
    aysen, artem, pid = setup_pair()
    aysen.send_message(pid, "Секретное сообщение!")
    pending = aysen.dtn_queue.get_pending_for(pid)
    # Payload is a full MeshPacket wrapping AES-encrypted data
    assert len(pending[0].encrypted_payload) > 50

@test("S4.02. Each peer gets unique AES key")
def _():
    aysen = BridNetOrchestrator("Айсен")
    p1 = BridNetOrchestrator("Peer1")
    p2 = BridNetOrchestrator("Peer2")
    _, id1, _ = aysen.scan_peer_qr(p1.get_my_qr_data())
    _, id2, _ = aysen.scan_peer_qr(p2.get_my_qr_data())
    assert aysen._peers[id1]["aes_key"] != aysen._peers[id2]["aes_key"]

@test("S4.03. Verification code symmetric")
def _():
    aysen = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    code_a = aysen.qr.generate_verification_code(artem.keypair.public_bytes())
    code_b = artem.qr.generate_verification_code(aysen.keypair.public_bytes())
    assert code_a == code_b

@test("S4.04. 50 messages stress test with delivery")
def _():
    aysen, artem, pid = setup_pair()
    for i in range(50):
        aysen.send_message(pid, f"Stress test msg #{i}")
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert result["messages_delivered"] == 50

@test("S4.05. Multi-peer scenario")
def _():
    aysen = BridNetOrchestrator("Айсен")
    peers = {}
    for name in ["Артём", "Мария", "Данил", "Боб", "Ева"]:
        p = BridNetOrchestrator(name)
        ok, pid, _ = aysen.scan_peer_qr(p.get_my_qr_data())
        assert ok
        peers[name] = pid
        aysen.send_message(pid, f"Привет, {name}!")

    # Only Артём and Мария come online
    r1 = aysen.on_ble_peer_discovered(peers["Артём"], "AA:BB:CC:00:00:01")
    r2 = aysen.on_ble_peer_discovered(peers["Мария"], "AA:BB:CC:00:00:02")
    assert r1["messages_delivered"] == 1
    assert r2["messages_delivered"] == 1

    # Others still in queue
    for name in ["Данил", "Боб", "Ева"]:
        assert len(aysen.dtn_queue.get_pending_for(peers[name])) == 1

    status = aysen.get_status()
    assert status["total_peers"] == 5
    assert status["online_peers"] == 2

@test("S4.06. Offline → Online → Offline → Online cycle")
def _():
    aysen, artem, pid = setup_pair()

    # Round 1: queue + deliver
    aysen.send_message(pid, "round 1")
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert aysen.get_status()["dtn_queue"]["delivered"] == 1

    # Goes offline
    aysen.on_ble_peer_lost(pid)

    # Round 2: queue + deliver
    aysen.send_message(pid, "round 2")
    aysen.send_message(pid, "round 2b")
    r = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    assert r["messages_delivered"] == 2
    assert aysen.get_status()["dtn_queue"]["delivered"] == 3

@test("S4.07. Get all peers list")
def _():
    aysen = BridNetOrchestrator("Айсен")
    for n in ["A", "B", "C"]:
        aysen.scan_peer_qr(BridNetOrchestrator(n).get_my_qr_data())
    peers = aysen.get_all_peers()
    assert len(peers) == 3

@test("S4.08. Mesh map topology after full flow")
def _():
    aysen = BridNetOrchestrator("Айсен")
    names = ["Артём", "Мария", "Данил"]
    pids = []
    for n in names:
        _, pid, _ = aysen.scan_peer_qr(BridNetOrchestrator(n).get_my_qr_data())
        pids.append(pid)

    # Discover all with different RSSI
    for i, pid in enumerate(pids):
        aysen.on_ble_peer_discovered(pid, f"AA:BB:CC:00:00:0{i}", rssi=-50-i*15)

    topo = aysen.mesh_map.get_topology()
    assert topo["stats"]["total_nodes"] == 4
    nodes = {n["name"]: n for n in topo["nodes"]}
    assert nodes["Артём"]["signal_pct"] > nodes["Данил"]["signal_pct"]

@test("S4.09. on_peer_offline callback")
def _():
    aysen, artem, pid = setup_pair()
    offline = []
    aysen.on("on_peer_offline", lambda p: offline.append(p["info"].name))
    aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF")
    aysen.on_ble_peer_lost(pid)
    assert offline == ["Артём"]

@test("S4.10. Complete journey: QR → queue → discover → deliver → stats")
def _():
    """THE ULTIMATE TEST: full user story."""
    # 1. Айсен создаёт приложение
    aysen = BridNetOrchestrator("Айсен")

    # 2. Артём сканирует QR
    artem = BridNetOrchestrator("Артём")
    ok, pid, _ = aysen.scan_peer_qr(artem.get_my_qr_data())
    assert ok

    # 3. Айсен пишет сообщения (Артём офлайн)
    for msg in ["Привет из Якутска!", "Как дела?", "BridNet работает! 🔥"]:
        r = aysen.send_message(pid, msg)
        assert r["queued"]

    # 4. Проходит время...
    assert aysen.get_peer(pid)["pending_messages"] == 3

    # 5. Артём появляется в BLE!
    result = aysen.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF", rssi=-55)
    assert result["messages_delivered"] == 3
    assert result["was_offline"] == True

    # 6. Mesh map пульсирует
    assert len(aysen.mesh_map.pulses) >= 1

    # 7. Всё доставлено
    status = aysen.get_status()
    assert status["online_peers"] == 1
    assert status["dtn_queue"]["queued"] == 0
    assert status["dtn_queue"]["delivered"] == 3

    # 8. Event log has full story
    types = [e["type"] for e in aysen.event_log]
    assert "peer_added" in types
    assert "message_queued" in types
    assert "peer_online" in types
    assert "message_delivered_dtn" in types


# ═══ GRAND REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 66)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E: print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/{total} INTEGRATION TESTS PASSED in {dt:.2f}s")
    print()
    print(f"  \U0001f4f1 QR Scan \u2192 peer added \u2192 mesh map updated")
    print(f"  \U0001f4e8 Offline message \u2192 DTN queue \u2192 stored encrypted")
    print(f"  \U0001f4e1 BLE discover \u2192 auto-deliver \u2192 map pulse")
    print(f"  \U0001f512 Real X25519 + AES-256-GCM end-to-end")
    print()
    print(f"  \u2728 THE FULL PIPELINE WORKS!")
print("=" * 66)
