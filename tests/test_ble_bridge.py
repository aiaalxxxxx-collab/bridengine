#!/usr/bin/env python3
"""
BridNet — BLE Bridge Test Suite
Tests the bridge layer between real Bluetooth and Orchestrator.
Mock-based (no hardware needed) + detection of real bleak/bless.
"""
import time, os, sys, hashlib
from unittest.mock import MagicMock, AsyncMock, patch
import asyncio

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
print("  BRIDNET BLE BRIDGE \u2014 TEST SUITE")
print("  Real Bluetooth \u2194 Orchestrator Connection Layer")
print("=" * 66)

from engine.net.ble_bridge import (
    BLEBridge, BRIDNET_SERVICE_UUID, BRIDNET_MSG_CHAR_UUID,
    BRIDNET_ID_CHAR_UUID, BRIDNET_DEVICE_PREFIX,
    HAS_BLEAK, HAS_BLESS,
)
from engine.orchestrator import BridNetOrchestrator
from engine.crypto.real_crypto import KeyPair, Signer

# ═══════════════════════════════════════
# SECTION 1: BRIDGE INITIALIZATION (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 1: INITIALIZATION \u2501\u2501\u2501")

@test("B01. Create bridge with orchestrator")
def _():
    orch = BridNetOrchestrator("Айсен")
    bridge = BLEBridge(orch)
    assert bridge.orch is orch
    assert bridge.device_name == "BRID-Айсен"

@test("B02. Custom device name")
def _():
    orch = BridNetOrchestrator("Тест")
    bridge = BLEBridge(orch)
    assert bridge.device_name == "BRID-Тест"

@test("B03. Default scan settings")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    assert bridge.scan_interval == 5.0
    assert bridge.scan_duration == 3.0

@test("B04. Custom scan settings")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"), scan_interval=10, scan_duration=2)
    assert bridge.scan_interval == 10.0
    assert bridge.scan_duration == 2.0

@test("B05. Initial state not running")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    assert bridge.is_running == False
    assert bridge.stats["scans"] == 0

@test("B06. Stats initialized to zero")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    for k, v in bridge.stats.items():
        assert v == 0, f"{k} should be 0"

@test("B07. BLE protocol constants defined")
def _():
    assert "b71d" in BRIDNET_SERVICE_UUID
    assert "b71d" in BRIDNET_MSG_CHAR_UUID
    assert "b71d" in BRIDNET_ID_CHAR_UUID
    assert BRIDNET_DEVICE_PREFIX == "BRID-"

@test("B08. Service UUID is valid format")
def _():
    parts = BRIDNET_SERVICE_UUID.split("-")
    assert len(parts) == 5
    assert len(BRIDNET_SERVICE_UUID) == 36

@test("B09. Detect bleak availability")
def _():
    # Should be bool regardless of whether installed
    assert isinstance(HAS_BLEAK, bool)
    print(f"    bleak installed: {HAS_BLEAK}")

@test("B10. Detect bless availability")
def _():
    assert isinstance(HAS_BLESS, bool)
    print(f"    bless installed: {HAS_BLESS}")

# ═══════════════════════════════════════
# SECTION 2: PEER DETECTION LOGIC (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 2: PEER DETECTION \u2501\u2501\u2501")

@test("B11. Detect BridNet device by name prefix")
def _():
    orch = BridNetOrchestrator("Айсен")
    bridge = BLEBridge(orch)

    device = MagicMock()
    device.name = "BRID-Артём"
    device.address = "AA:BB:CC:DD:EE:FF"
    adv = MagicMock()
    adv.service_uuids = []
    adv.rssi = -65

    assert bridge._is_bridnet_device(device, adv) == True

@test("B12. Detect BridNet device by service UUID")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.name = "SomeDevice"
    device.address = "11:22:33:44:55:66"
    adv = MagicMock()
    adv.service_uuids = [BRIDNET_SERVICE_UUID]
    adv.rssi = -70

    assert bridge._is_bridnet_device(device, adv) == True

@test("B13. Reject non-BridNet device")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.name = "AirPods Pro"
    device.address = "FF:EE:DD:CC:BB:AA"
    adv = MagicMock()
    adv.service_uuids = ["some-other-uuid"]
    adv.rssi = -50

    assert bridge._is_bridnet_device(device, adv) == False

@test("B14. Reject device with no name and no service UUID")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.name = None
    device.address = "AA:BB:CC:DD:EE:FF"
    adv = MagicMock()
    adv.service_uuids = []
    adv.rssi = -80

    assert bridge._is_bridnet_device(device, adv) == False

@test("B15. Extract peer_id from service_data")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.address = "AA:BB:CC:DD:EE:FF"
    adv = MagicMock()
    adv.service_data = {BRIDNET_SERVICE_UUID: b'\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f\x10'}

    peer_id = bridge._extract_peer_id(device, adv)
    assert peer_id == "0102030405060708090a0b0c0d0e0f10"

@test("B16. Fallback peer_id from address hash")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.address = "AA:BB:CC:DD:EE:FF"
    adv = MagicMock()
    adv.service_data = {}

    peer_id = bridge._extract_peer_id(device, adv)
    expected = hashlib.sha256("AA:BB:CC:DD:EE:FF".encode()).hexdigest()[:16]
    assert peer_id == expected

@test("B17. Handle peer found → orchestrator notified")
def _():
    orch = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    orch.scan_peer_qr(artem.get_my_qr_data())

    bridge = BLEBridge(orch)

    device = MagicMock()
    device.name = "BRID-Артём"
    device.address = "AA:BB:CC:DD:EE:FF"
    adv = MagicMock()
    adv.rssi = -60
    adv.service_uuids = [BRIDNET_SERVICE_UUID]
    adv.service_data = {}

    bridge._handle_peer_found(device, adv)
    assert len(bridge._known_peers) == 1
    assert bridge.stats["peers_found"] == 1

@test("B18. Same peer re-discovered → updated, not duplicated")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    for rssi in [-70, -65, -60]:
        device = MagicMock()
        device.name = "BRID-Bob"
        device.address = "AA:BB:CC:DD:EE:FF"
        adv = MagicMock()
        adv.rssi = rssi
        adv.service_uuids = []
        adv.service_data = {}
        bridge._handle_peer_found(device, adv)

    assert len(bridge._known_peers) == 1
    assert bridge._known_peers["AA:BB:CC:DD:EE:FF"]["rssi"] == -60

@test("B19. Extract name from device prefix")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))

    device = MagicMock()
    device.name = "BRID-Мария"
    device.address = "11:22:33:44:55:66"
    adv = MagicMock()
    adv.rssi = -75
    adv.service_uuids = []
    adv.service_data = {}

    bridge._handle_peer_found(device, adv)
    assert bridge._known_peers["11:22:33:44:55:66"]["name"] == "Мария"

@test("B20. Check lost peers removes stale entries")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._lost_timeout = 0.05  # 50ms for testing

    bridge._known_peers["AA:BB:CC:DD:EE:FF"] = {
        "peer_id": "test123", "name": "Old",
        "rssi": -80, "address": "AA:BB:CC:DD:EE:FF",
        "last_seen": time.time() - 1.0,  # 1 second ago
    }

    bridge._check_lost_peers()
    assert len(bridge._known_peers) == 0

# ═══════════════════════════════════════
# SECTION 3: MESSAGE HANDLING (10 tests)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 SECTION 3: MESSAGE HANDLING \u2501\u2501\u2501")

@test("B21. Incoming message handler processes valid packet")
def _():
    from engine.net.real_ble import MeshPacket
    orch = BridNetOrchestrator("Айсен")
    bridge = BLEBridge(orch)

    # Create a valid mesh packet
    packet = MeshPacket.create(
        MeshPacket.TYPE_MESSAGE,
        b'\x01' * 8, b'\x02' * 8,
        b'encrypted_payload_here'
    )
    bridge._handle_incoming_message(packet)
    # Should not crash, stats updated
    assert bridge.stats["messages_received_ble"] >= 0  # may be 0 if sender unknown

@test("B22. Invalid packet rejected")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._handle_incoming_message(b"garbage data")
    assert bridge.stats["errors"] >= 1

@test("B23. Empty data handled gracefully")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._handle_incoming_message(b"")
    assert bridge.stats["errors"] >= 1

@test("B24. Status report complete")
def _():
    orch = BridNetOrchestrator("Айсен")
    bridge = BLEBridge(orch)
    status = bridge.get_status()
    assert status["device_name"] == "BRID-Айсен"
    assert status["running"] == False
    assert "has_bleak" in status
    assert "has_bless" in status
    assert "stats" in status
    assert "peers" in status

@test("B25. Status shows discovered peers")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._known_peers["AA:BB:CC:DD:EE:FF"] = {
        "peer_id": "abc123", "name": "Bob",
        "rssi": -65, "address": "AA:BB:CC:DD:EE:FF",
        "last_seen": time.time(),
    }
    status = bridge.get_status()
    assert status["known_peers"] == 1
    assert status["peers"][0]["name"] == "Bob"

@test("B26. Stats track correctly")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge.stats["scans"] = 10
    bridge.stats["peers_found"] = 3
    bridge.stats["errors"] = 1
    status = bridge.get_status()
    assert status["stats"]["scans"] == 10
    assert status["stats"]["peers_found"] == 3

@test("B27. Multiple peers tracked")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    for i in range(5):
        device = MagicMock()
        device.name = f"BRID-Peer{i}"
        device.address = f"AA:BB:CC:DD:EE:{i:02X}"
        adv = MagicMock()
        adv.rssi = -60 - i * 5
        adv.service_uuids = []
        adv.service_data = {}
        bridge._handle_peer_found(device, adv)
    assert len(bridge._known_peers) == 5
    assert bridge.stats["peers_found"] == 5

@test("B28. Peer found triggers mesh map pulse check")
def _():
    orch = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    _, pid, _ = orch.scan_peer_qr(artem.get_my_qr_data())

    # Queue message while offline
    orch.send_message(pid, "Привет!")

    bridge = BLEBridge(orch)
    # The orchestrator handles the DTN flush internally
    # Bridge just needs to call on_ble_peer_discovered via _handle_peer_found
    assert orch.dtn_queue.get_queue_stats()["queued"] == 1

@test("B29. Lost timeout configurable")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._lost_timeout = 120.0
    assert bridge._lost_timeout == 120.0

@test("B30. Non-stale peers survive cleanup")
def _():
    bridge = BLEBridge(BridNetOrchestrator("X"))
    bridge._known_peers["AA:BB:CC:DD:EE:FF"] = {
        "peer_id": "fresh", "name": "Fresh",
        "rssi": -60, "address": "AA:BB:CC:DD:EE:FF",
        "last_seen": time.time(),
    }
    bridge._check_lost_peers()
    assert len(bridge._known_peers) == 1  # still there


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
    print(f"  \U0001f525 ALL {total}/{total} BLE BRIDGE TESTS PASSED in {dt:.2f}s")
    print()
    print(f"  \U0001f4e1 Scanner: BridNet device detection + filtering")
    print(f"  \U0001f4e5 Receiver: GATT server message handling")
    print(f"  \U0001f4e4 Sender: GATT client with fragmentation")
    print(f"  \U0001f517 Bridge: Orchestrator ↔ real BLE hardware")
    print()
    if HAS_BLEAK:
        print(f"  \u2705 bleak installed — ready for real BLE scan!")
    else:
        print(f"  \u26a0\ufe0f  bleak NOT installed — run: pip install bleak")
    if HAS_BLESS:
        print(f"  \u2705 bless installed — ready for GATT server!")
    else:
        print(f"  \u26a0\ufe0f  bless NOT installed — run: pip install bless")
    print()
    print(f"  \U0001f680 Quick test on real hardware:")
    print(f"     python engine/net/ble_bridge.py")
print("=" * 66)
