#!/usr/bin/env python3
"""
BridNet — WOW Features Test Suite
Tests: Mesh Map + QR Onboarding + Offline Queue (DTN)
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
print("  BRIDNET WOW FEATURES \u2014 COMPLETE TEST SUITE")
print("  Mesh Map \u00b7 QR Onboarding \u00b7 Offline DTN Queue")
print("=" * 66)

# ═══════════════════════════════════════
# SECTION 1: MESH MAP (20 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 1: MESH MAP \u2501\u2501\u2501")

from engine.visualization.mesh_map import MeshMap, RSSICalculator, MapNode

print("\n--- RSSI Calculator ---")

@test("RC01. RSSI -69 = ~1 meter")
def _():
    d = RSSICalculator.rssi_to_distance(-69, measured_power=-69)
    assert 0.9 <= d <= 1.1, f"Expected ~1m, got {d}"

@test("RC02. RSSI -60 = closer than 1m")
def _():
    d = RSSICalculator.rssi_to_distance(-60, measured_power=-69)
    assert d < 1.0, f"Expected <1m, got {d}"

@test("RC03. RSSI -90 = far away")
def _():
    d = RSSICalculator.rssi_to_distance(-90, measured_power=-69)
    assert d > 5.0, f"Expected >5m, got {d}"

@test("RC04. RSSI 0 = unknown (-1)")
def _():
    assert RSSICalculator.rssi_to_distance(0) == -1.0

@test("RC05. Signal quality labels")
def _():
    assert RSSICalculator.distance_to_signal_quality(0.5) == "excellent"
    assert RSSICalculator.distance_to_signal_quality(3.0) == "good"
    assert RSSICalculator.distance_to_signal_quality(10.0) == "fair"
    assert RSSICalculator.distance_to_signal_quality(20.0) == "weak"
    assert RSSICalculator.distance_to_signal_quality(50.0) == "very_weak"

@test("RC06. RSSI to percentage")
def _():
    pct = RSSICalculator.rssi_to_percentage(-30)
    assert pct == 100
    pct2 = RSSICalculator.rssi_to_percentage(-100)
    assert pct2 == 0

print("\n--- Map Nodes & Links ---")

@test("MM01. Create map with self node")
def _():
    m = MeshMap("me", "Айсен")
    assert len(m.nodes) == 1
    assert m.nodes["me"].is_self

@test("MM02. Add peer")
def _():
    m = MeshMap("me", "Айсен")
    node = m.add_peer("bob", "Боб", rssi=-65)
    assert "bob" in m.nodes
    assert node.distance_m > 0

@test("MM03. Auto-create link on add_peer")
def _():
    m = MeshMap("me", "Айсен")
    m.add_peer("bob", "Боб")
    assert len(m.links) == 1

@test("MM04. Add custom link")
def _():
    m = MeshMap("me")
    m.add_peer("a", "A"); m.add_peer("b", "B")
    link = m.add_link("a", "b", rssi=-75, transport="WiFi")
    assert link.transport == "WiFi"
    assert len(m.links) == 3  # me↔a, me↔b, a↔b

@test("MM05. Remove peer removes links")
def _():
    m = MeshMap("me")
    m.add_peer("a", "A")
    assert len(m.links) == 1
    m.remove_peer("a")
    assert len(m.links) == 0
    assert "a" not in m.nodes

@test("MM06. Node position based on RSSI distance")
def _():
    m = MeshMap("me")
    close = m.add_peer("close", "Close", rssi=-50)
    far = m.add_peer("far", "Far", rssi=-95)
    # Far node should be further from center
    import math
    cx, cy = m.nodes["me"].x, m.nodes["me"].y
    d_close = math.sqrt((close.x - cx)**2 + (close.y - cy)**2)
    d_far = math.sqrt((far.x - cx)**2 + (far.y - cy)**2)
    assert d_far > d_close, "Far node should be further on canvas"

@test("MM07. Unique colors per node")
def _():
    m = MeshMap("me")
    m.add_peer("a", "A"); m.add_peer("b", "B"); m.add_peer("c", "C")
    colors = [n.color for n in m.nodes.values() if not n.is_self]
    # At least 2 of 3 should be different (hash-based)
    assert len(set(colors)) >= 2

print("\n--- Pulse Animation ---")

@test("MM08. Trigger pulse")
def _():
    m = MeshMap("me")
    m.add_peer("bob", "Боб")
    pulse = m.trigger_pulse("me", "bob")
    assert pulse.progress == 0.0
    assert len(m.pulses) == 1

@test("MM09. Update pulse progress")
def _():
    m = MeshMap("me")
    m.add_peer("bob", "Боб")
    m.trigger_pulse("me", "bob", duration=0.5)
    time.sleep(0.3)
    active = m.update_pulses()
    assert len(active) == 1
    assert active[0].progress > 0.3

@test("MM10. Pulse completes and removes")
def _():
    m = MeshMap("me")
    m.add_peer("bob", "Боб")
    m.trigger_pulse("me", "bob", duration=0.05)
    time.sleep(0.1)
    active = m.update_pulses()
    assert len(active) == 0

@test("MM11. Node pulsing flag")
def _():
    m = MeshMap("me")
    m.add_peer("bob", "Боб")
    m.trigger_pulse("me", "bob", duration=2.0)
    assert m.nodes["bob"].pulse_until > time.time()

print("\n--- Topology Export ---")

@test("MM12. Get topology")
def _():
    m = MeshMap("me", "Айсен")
    m.add_peer("a", "A", rssi=-60); m.add_peer("b", "B", rssi=-80)
    topo = m.get_topology()
    assert topo["stats"]["total_nodes"] == 3
    assert topo["stats"]["total_links"] == 2
    assert len(topo["nodes"]) == 3

@test("MM13. Node info with signal quality")
def _():
    m = MeshMap("me")
    m.add_peer("bob", "Боб", rssi=-65)
    info = m.get_node_info("bob")
    assert info["quality"] in ("excellent", "good", "fair")
    assert info["signal_pct"] > 0

@test("MM14. Cleanup stale nodes")
def _():
    m = MeshMap("me")
    n = m.add_peer("old", "Old")
    m.nodes["old"].last_seen = time.time() - 120
    m.cleanup_stale(timeout=60)
    assert "old" not in m.nodes

# ═══════════════════════════════════════
# SECTION 2: QR ONBOARDING (20 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 2: QR ONBOARDING \u2501\u2501\u2501")

from engine.crypto.real_crypto import KeyPair, Signer
from engine.onboarding.qr_onboard import QROnboarding, PeerInfo

print("\n--- QR Generation ---")

@test("QR01. Generate QR data")
def _():
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Айсен")
    data = qr.generate_qr_data()
    assert data.startswith("BRID:")
    assert "Айсен" in data or "0JDQudGB0LXQvQ" in data  # name or base64

@test("QR02. QR data fits in standard QR code")
def _():
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Айсен")
    size = qr.get_qr_size()
    assert size <= 512, f"QR data too large: {size} bytes"

@test("QR03. Generate PeerInfo")
def _():
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Тест")
    info = qr.generate_my_info()
    assert len(info.public_key) == 32
    assert len(info.sign_key) == 32
    assert info.name == "Тест"

@test("QR04. PeerInfo to_dict/from_dict")
def _():
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Round")
    info = qr.generate_my_info()
    d = info.to_dict()
    restored = PeerInfo.from_dict(d)
    assert restored.public_key == info.public_key
    assert restored.name == info.name

print("\n--- QR Parsing ---")

@test("QR05. Parse valid QR data")
def _():
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Alice")
    data = qr.generate_qr_data()
    parsed = qr.parse_qr_data(data)
    assert parsed is not None
    assert parsed.name == "Alice"

@test("QR06. Parse invalid prefix = None")
def _():
    qr = QROnboarding(KeyPair(), Signer())
    assert qr.parse_qr_data("FAKE:data") is None

@test("QR07. Parse garbage = None")
def _():
    qr = QROnboarding(KeyPair(), Signer())
    assert qr.parse_qr_data("BRID:{invalid json}}}") is None

@test("QR08. Parse empty = None")
def _():
    qr = QROnboarding(KeyPair(), Signer())
    assert qr.parse_qr_data("") is None

print("\n--- Peer Verification ---")

@test("QR09. Full onboarding flow")
def _():
    alice_kp = KeyPair(); alice_sg = Signer()
    bob_kp = KeyPair(); bob_sg = Signer()

    alice_qr = QROnboarding(alice_kp, alice_sg, "Alice")
    bob_qr = QROnboarding(bob_kp, bob_sg, "Bob")

    # Alice generates QR, Bob scans
    alice_data = alice_qr.generate_qr_data()
    ok, peer, msg = bob_qr.verify_and_add_peer(alice_data)
    assert ok, f"Onboarding failed: {msg}"
    assert peer.name == "Alice"
    assert "✅" in msg

@test("QR10. Duplicate peer rejected")
def _():
    kp = KeyPair(); sg = Signer()
    bob = QROnboarding(kp, sg, "Bob")
    alice_qr = QROnboarding(KeyPair(), Signer(), "Alice")
    data = alice_qr.generate_qr_data()
    bob.verify_and_add_peer(data)  # first time
    ok, _, msg = bob.verify_and_add_peer(data)  # duplicate
    assert not ok and "already" in msg

@test("QR11. Self-add rejected")
def _():
    kp = KeyPair(); sg = Signer()
    me = QROnboarding(kp, sg, "Me")
    data = me.generate_qr_data()
    ok, _, msg = me.verify_and_add_peer(data)
    assert not ok and "yourself" in msg

@test("QR12. Expired QR rejected")
def _():
    import json, base64
    kp = KeyPair(); sg = Signer()
    qr = QROnboarding(kp, sg, "Old")
    info = qr.generate_my_info()
    info.timestamp = int(time.time()) - 100000  # very old
    d = info.to_dict()
    data = "BRID:" + json.dumps(d, separators=(',', ':'))
    bob = QROnboarding(KeyPair(), Signer(), "Bob")
    ok, _, msg = bob.verify_and_add_peer(data)
    assert not ok and "expired" in msg.lower()

@test("QR13. Verified peers list")
def _():
    bob = QROnboarding(KeyPair(), Signer(), "Bob")
    for i in range(3):
        data = QROnboarding(KeyPair(), Signer(), f"Peer{i}").generate_qr_data()
        bob.verify_and_add_peer(data)
    assert len(bob.get_verified_peers()) == 3

@test("QR14. is_peer_verified")
def _():
    bob = QROnboarding(KeyPair(), Signer(), "Bob")
    alice = QROnboarding(KeyPair(), Signer(), "Alice")
    data = alice.generate_qr_data()
    bob.verify_and_add_peer(data)
    info = alice.generate_my_info()
    assert bob.is_peer_verified(info.node_id)

@test("QR15. Verification code (safety number)")
def _():
    alice_kp = KeyPair(); bob_kp = KeyPair()
    qr_a = QROnboarding(alice_kp, Signer())
    qr_b = QROnboarding(bob_kp, Signer())
    # Both should see same code
    code_a = qr_a.generate_verification_code(bob_kp.public_bytes())
    code_b = qr_b.generate_verification_code(alice_kp.public_bytes())
    assert code_a == code_b
    assert len(code_a.replace(" ", "")) == 30  # 6x5 digits

# ═══════════════════════════════════════
# SECTION 3: OFFLINE QUEUE / DTN (20 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 3: OFFLINE MESSAGE QUEUE (DTN) \u2501\u2501\u2501")

from engine.dtn.message_queue import OfflineMessageQueue, MessageStatus

print("\n--- Enqueue & Retrieve ---")

@test("DQ01. Enqueue message")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"encrypted_data", "Bob")
    assert msg.status == MessageStatus.QUEUED
    assert msg.msg_id

@test("DQ02. Get pending for recipient")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"msg1", "Bob")
    q.enqueue("bob", b"msg2", "Bob")
    q.enqueue("alice", b"msg3", "Alice")
    pending = q.get_pending_for("bob")
    assert len(pending) == 2

@test("DQ03. Get all pending")
def _():
    q = OfflineMessageQueue()
    q.enqueue("a", b"1"); q.enqueue("b", b"2"); q.enqueue("c", b"3")
    assert len(q.get_all_pending()) == 3

@test("DQ04. Priority ordering")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"low", priority=10)
    q.enqueue("bob", b"high", priority=1)
    pending = q.get_pending_for("bob")
    assert pending[0].encrypted_payload == b"high"

@test("DQ05. Get specific message")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    found = q.get_message(msg.msg_id)
    assert found.recipient_id == "bob"

print("\n--- Status Transitions ---")

@test("DQ06. Mark sending")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_sending(msg.msg_id)
    updated = q.get_message(msg.msg_id)
    assert updated.status == MessageStatus.SENDING
    assert updated.attempts == 1

@test("DQ07. Mark delivered")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_delivered(msg.msg_id)
    updated = q.get_message(msg.msg_id)
    assert updated.status == MessageStatus.DELIVERED
    assert updated.delivered_at > 0

@test("DQ08. Mark failed")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_failed(msg.msg_id)
    assert q.get_message(msg.msg_id).status == MessageStatus.FAILED

@test("DQ09. Delivered not in pending")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_delivered(msg.msg_id)
    assert len(q.get_pending_for("bob")) == 0

print("\n--- Peer Discovery (the MAGIC) ---")

@test("DQ10. on_peer_discovered returns pending messages")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"msg1", "Bob")
    q.enqueue("bob", b"msg2", "Bob")
    # Bob appears in BLE range!
    ready = q.on_peer_discovered("bob")
    assert len(ready) == 2, "Should return both pending messages"

@test("DQ11. on_peer_discovered only returns for that peer")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"for_bob")
    q.enqueue("alice", b"for_alice")
    ready = q.on_peer_discovered("bob")
    assert len(ready) == 1
    assert ready[0].recipient_id == "bob"

@test("DQ12. No pending = empty list")
def _():
    q = OfflineMessageQueue()
    assert q.on_peer_discovered("nobody") == []

@test("DQ13. Retry interval respected")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_sending(msg.msg_id)
    # Reset to queued for retry
    q.db.execute("UPDATE offline_queue SET status=0, last_attempt=? WHERE msg_id=?",
                 (time.time(), msg.msg_id))
    q.db.commit()
    ready = q.on_peer_discovered("bob")
    assert len(ready) == 0  # too soon to retry

print("\n--- Expiration & Cleanup ---")

@test("DQ14. Cleanup expired messages")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data", ttl=0.01)
    time.sleep(0.05)
    expired = q.cleanup_expired()
    assert expired == 1
    assert q.get_message(msg.msg_id).status == MessageStatus.EXPIRED

@test("DQ15. Non-expired messages survive cleanup")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"data", ttl=3600)
    assert q.cleanup_expired() == 0

@test("DQ16. Purge old delivered messages")
def _():
    q = OfflineMessageQueue()
    msg = q.enqueue("bob", b"data")
    q.mark_delivered(msg.msg_id)
    q.db.execute("UPDATE offline_queue SET delivered_at=? WHERE msg_id=?",
                 (time.time() - 100000, msg.msg_id))
    q.db.commit()
    purged = q.purge_delivered(older_than=1000)
    assert purged == 1

print("\n--- Stats & Callbacks ---")

@test("DQ17. Queue stats")
def _():
    q = OfflineMessageQueue()
    q.enqueue("a", b"1"); q.enqueue("b", b"2")
    msg = q.enqueue("c", b"3"); q.mark_delivered(msg.msg_id)
    stats = q.get_queue_stats()
    assert stats["queued"] == 2
    assert stats["delivered"] == 1
    assert stats["total"] == 3

@test("DQ18. Recipient stats")
def _():
    q = OfflineMessageQueue()
    q.enqueue("bob", b"1", "Bob"); q.enqueue("bob", b"2", "Bob")
    q.enqueue("alice", b"3", "Alice")
    rs = q.get_recipient_stats()
    assert len(rs) == 2
    assert rs[0]["pending"] == 2  # bob has more

@test("DQ19. Callback on_delivered fires")
def _():
    q = OfflineMessageQueue()
    delivered = []
    q.on("on_delivered", lambda m: delivered.append(m.msg_id))
    msg = q.enqueue("bob", b"data")
    q.mark_delivered(msg.msg_id)
    assert len(delivered) == 1

@test("DQ20. Callback on_queued fires")
def _():
    q = OfflineMessageQueue()
    queued = []
    q.on("on_queued", lambda m: queued.append(m.recipient_id))
    q.enqueue("bob", b"data")
    assert queued == ["bob"]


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
    print(f"  \U0001f525 ALL {total}/{total} WOW TESTS PASSED in {dt:.2f}s")
    print()
    print(f"  \U0001f5fa\ufe0f  Mesh Map — real-time network visualization")
    print(f"  \U0001f4f1 QR Onboarding — 3-second peer pairing")
    print(f"  \U0001f4e8 DTN Queue — offline store-carry-forward")
    print()
    print(f"  \u2728 These are the features that make the demo video WOW")
print("=" * 66)
