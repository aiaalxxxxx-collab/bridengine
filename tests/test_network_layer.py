#!/usr/bin/env python3
"""
BridNet — NETWORK LAYER TEST SUITE
60 tests. Zero tolerance. Navy SEAL BUD/S.
"""
import time, os, sys, hashlib, asyncio
from unittest.mock import MagicMock, AsyncMock, patch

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
print("  \U0001f3d6\ufe0f  NAVY SEAL BUD/S \u2014 NETWORK LAYER TEST")
print("  Manager \u00b7 WiFi \u00b7 Heartbeat \u00b7 Router \u00b7 Integration")
print("  60 tests. Zero tolerance. One fail = mission abort.")
print("=" * 66)

from engine.orchestrator import BridNetOrchestrator
from engine.net.manager import NetworkManager, TransportRoute, FAILOVER_CHAIN
from engine.net.wifi_bridge import WiFiBridge, get_local_ip
from engine.net.heartbeat import Heartbeat, PING_OP, PONG_OP
from engine.net.mesh_router import MeshRouter

# ═══════════════════════════════════════
# PHASE 1: TRANSPORT ROUTE (5)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 1: TRANSPORT ROUTE \u2501\u2501\u2501")

@test("TR01. Create route with defaults")
def _():
    r = TransportRoute("ble", "AA:BB:CC:DD:EE:FF")
    assert r.transport == "ble"
    assert r.rtt == 999.0
    assert r.failures == 0

@test("TR02. Score = RTT + failure penalty")
def _():
    r = TransportRoute("wifi", "192.168.1.1:7780", rtt=50.0)
    assert r.score() == 50.0
    r.failures = 2
    assert r.score() == 250.0

@test("TR03. Lower RTT = better score")
def _():
    fast = TransportRoute("wifi", "a", rtt=10.0)
    slow = TransportRoute("ble", "b", rtt=200.0)
    assert fast.score() < slow.score()

@test("TR04. Failover chain has correct order")
def _():
    names = [t for t, _ in FAILOVER_CHAIN]
    assert names[0] == "wifi"
    assert names[1] == "ble"

@test("TR05. Failover timeouts increase")
def _():
    timeouts = [t for _, t in FAILOVER_CHAIN]
    for i in range(len(timeouts) - 1):
        assert timeouts[i] <= timeouts[i+1]

# ═══════════════════════════════════════
# PHASE 2: NETWORK MANAGER (15)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 2: NETWORK MANAGER \u2501\u2501\u2501")

@test("NM01. Create manager")
def _():
    orch = BridNetOrchestrator("Test")
    nm = NetworkManager(orch)
    assert nm.orch is orch
    assert nm._running == False

@test("NM02. Stats initialized")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    assert nm.stats["tx"] == 0
    assert nm.stats["rx"] == 0

@test("NM03. Update route")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("peer1", "ble", "AA:BB:CC:DD:EE:FF", rtt=50.0)
    assert "peer1" in nm._routes
    assert nm._routes["peer1"]["ble"].rtt == 50.0

@test("NM04. Update existing route")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=100.0)
    nm.update_route("p", "ble", "AA:BB", rtt=30.0)
    assert nm._routes["p"]["ble"].rtt == 30.0
    assert nm._routes["p"]["ble"].failures == 0

@test("NM05. Multiple transports per peer")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=100.0)
    nm.update_route("p", "wifi", "1.2.3.4:7780", rtt=20.0)
    assert len(nm._routes["p"]) == 2

@test("NM06. Best route = lowest score")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=150.0)
    nm.update_route("p", "wifi", "1.2.3.4:7780", rtt=20.0)
    best = nm._best_route("p")
    assert best.transport == "wifi"

@test("NM07. Best route considers failures")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "wifi", "1.2.3.4", rtt=20.0)
    nm.update_route("p", "ble", "AA:BB", rtt=100.0)
    nm._routes["p"]["wifi"].failures = 5
    best = nm._best_route("p")
    assert best.transport == "ble"

@test("NM08. Remove route")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB")
    nm.remove_route("p", "ble")
    assert "ble" not in nm._routes.get("p", {})

@test("NM09. Get peer routes sorted by score")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=150.0)
    nm.update_route("p", "wifi", "1.2.3.4:7780", rtt=20.0)
    nm.update_route("p", "tor", "xyz.onion", rtt=500.0)
    routes = nm.get_peer_routes("p")
    assert routes[0]["transport"] == "wifi"
    assert routes[-1]["transport"] == "tor"

@test("NM10. No route for unknown peer")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    assert nm._best_route("nobody") is None

@test("NM11. on_ble_message updates stats")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.on_ble_message("sender", b"test data")
    assert nm.stats["rx"] == 1
    assert nm.stats["rx_bytes"] == 9

@test("NM12. on_wifi_message updates stats")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.on_wifi_message("sender", b"wifi data")
    assert nm.stats["rx"] == 1

@test("NM13. on_peer_discovered updates route + orch")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    nm.on_peer_discovered("p1", "ble", "AA:BB", rssi=-65)
    assert "p1" in nm._routes
    assert nm._routes["p1"]["ble"].address == "AA:BB"

@test("NM14. DTN store fallback")
def _():
    from engine.dtn.message_queue import OfflineMessageQueue
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    nm.dtn = OfflineMessageQueue()
    nm._store_dtn("peer1", b"offline data")
    assert nm.stats["dtn_stores"] == 1
    assert len(nm.dtn.get_pending_for("peer1")) == 1

@test("NM15. Status report")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB")
    status = nm.get_status()
    assert "routes" in status
    assert "stats" in status
    assert "p" in status["routes"]

# ═══════════════════════════════════════
# PHASE 3: WIFI BRIDGE (10)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 3: WIFI BRIDGE \u2501\u2501\u2501")

@test("WF01. Create WiFi bridge")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    assert wb.port == 7780
    assert wb.is_running == False

@test("WF02. Custom port")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"), port=9999)
    assert wb.port == 9999

@test("WF03. Get local IP")
def _():
    ip = get_local_ip()
    assert ip
    assert "." in ip

@test("WF04. Stats initialized")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    assert wb.stats["messages_sent"] == 0
    assert wb.stats["peers_found"] == 0

@test("WF05. Peer tracking")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    wb._peers["192.168.1.10"] = {
        "peer_id": "abc", "name": "Bob",
        "port": 7780, "ip": "192.168.1.10",
        "last_seen": time.time(),
    }
    assert wb._ip_to_peer_id("192.168.1.10") == "abc"

@test("WF06. Unknown IP → None")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    assert wb._ip_to_peer_id("1.2.3.4") is None

@test("WF07. Multiple peers tracked")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    for i in range(5):
        wb._peers[f"192.168.1.{i}"] = {
            "peer_id": f"peer{i}", "name": f"P{i}",
            "port": 7780, "ip": f"192.168.1.{i}",
            "last_seen": time.time(),
        }
    assert len(wb._peers) == 5

@test("WF08. Status report")
def _():
    wb = WiFiBridge(BridNetOrchestrator("X"))
    status = wb.get_status()
    assert "running" in status
    assert "local_ip" in status
    assert "has_zeroconf" in status
    assert "peers" in status

@test("WF09. Service name format")
def _():
    from engine.net.wifi_bridge import BRIDNET_MDNS_SERVICE
    assert "_bridnet._tcp.local." == BRIDNET_MDNS_SERVICE

@test("WF10. Port constant")
def _():
    from engine.net.wifi_bridge import BRIDNET_TCP_PORT
    assert BRIDNET_TCP_PORT == 7780

# ═══════════════════════════════════════
# PHASE 4: HEARTBEAT (10)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 4: HEARTBEAT \u2501\u2501\u2501")

@test("HB01. Create heartbeat")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    hb = Heartbeat(nm)
    assert hb.manager is nm

@test("HB02. Stats initialized")
def _():
    hb = Heartbeat(NetworkManager(BridNetOrchestrator("X")))
    assert hb.stats["pings_sent"] == 0
    assert hb.stats["pongs_received"] == 0

@test("HB03. PING_OP and PONG_OP defined")
def _():
    assert PING_OP == b'\x01'
    assert PONG_OP == b'\x02'
    assert PING_OP != PONG_OP

@test("HB04. Handle PING → returns True")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    hb = Heartbeat(nm)
    ping = PING_OP + b'\xaa\xbb\xcc\xdd'
    # No event loop in sync test — heartbeat handles gracefully
    result = hb.handle_message("sender", ping, "ble")
    assert result == True

@test("HB05. Handle PONG with matching txid")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("peer1", "ble", "AA:BB", rtt=999.0)
    hb = Heartbeat(nm)

    txid = b'\x11\x22\x33\x44'
    hb._pings[txid] = ("peer1", "ble", time.time() - 0.05)

    pong = PONG_OP + txid
    result = hb.handle_message("peer1", pong, "ble")
    assert result == True
    assert hb.stats["pongs_received"] == 1

@test("HB06. RTT updated after PONG")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("peer1", "ble", "AA:BB", rtt=999.0)
    hb = Heartbeat(nm)

    txid = b'\x11\x22\x33\x44'
    hb._pings[txid] = ("peer1", "ble", time.time() - 0.1)

    hb.handle_message("peer1", PONG_OP + txid, "ble")
    route = nm._routes["peer1"]["ble"]
    assert route.rtt < 200

@test("HB07. Unknown PONG ignored")
def _():
    hb = Heartbeat(NetworkManager(BridNetOrchestrator("X")))
    result = hb.handle_message("x", PONG_OP + b'\xff\xff\xff\xff', "ble")
    assert result == True
    assert hb.stats["pongs_received"] == 0

@test("HB08. Non-ping/pong data → False")
def _():
    hb = Heartbeat(NetworkManager(BridNetOrchestrator("X")))
    assert hb.handle_message("x", b"hello world", "ble") == False

@test("HB09. Short data → False")
def _():
    hb = Heartbeat(NetworkManager(BridNetOrchestrator("X")))
    assert hb.handle_message("x", b"\x01", "ble") == False

@test("HB10. Get stats")
def _():
    hb = Heartbeat(NetworkManager(BridNetOrchestrator("X")))
    stats = hb.get_stats()
    assert "stats" in stats
    assert "active_pings" in stats
    assert "tracked_peers" in stats

# ═══════════════════════════════════════
# PHASE 5: MESH ROUTER (10)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 5: MESH ROUTER \u2501\u2501\u2501")

@test("MR01. Create router")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    mr = MeshRouter(nm)
    assert mr.max_ttl == 5

@test("MR02. Update topology")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    mr = MeshRouter(nm)
    mr.update_topology("A", ["B", "C"])
    assert "B" in mr._topology["A"]
    assert "C" in mr._topology["A"]

@test("MR03. BFS builds next_hop table")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    mr = MeshRouter(nm)

    my_id = orch.my_id
    mr.update_topology(my_id, ["A", "B"])
    mr.update_topology("A", [my_id, "C"])
    mr.update_topology("C", ["A", "D"])

    assert mr._next_hop.get("A") == "A"
    assert mr._next_hop.get("C") == "A"
    assert mr._next_hop.get("D") == "A"

@test("MR04. Estimate hops")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    mr = MeshRouter(nm)

    my_id = orch.my_id
    mr.update_topology(my_id, ["A"])
    mr.update_topology("A", [my_id, "B"])
    mr.update_topology("B", ["A", "C"])

    assert mr._estimate_hops("A") == 1
    assert mr._estimate_hops("B") == 2
    assert mr._estimate_hops("C") == 3
    assert mr._estimate_hops("Z") == -1

@test("MR05. Route info for direct peer")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("peer1", "ble", "AA:BB", rtt=50.0)
    mr = MeshRouter(nm)
    info = mr.get_route_info("peer1")
    assert info["direct"] == True

@test("MR06. Route info for multi-hop peer")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    mr = MeshRouter(nm)
    mr.update_topology(orch.my_id, ["A"])
    mr.update_topology("A", [orch.my_id, "target"])
    info = mr.get_route_info("target")
    assert info["direct"] == False
    assert info["next_hop"] == "A"[:8]

@test("MR07. Empty topology → no routes")
def _():
    mr = MeshRouter(NetworkManager(BridNetOrchestrator("X")))
    assert mr._next_hop == {}

@test("MR08. Topology update rebuilds routes")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    mr = MeshRouter(nm)
    mr.update_topology(orch.my_id, ["A"])
    assert "A" in mr._next_hop
    mr.update_topology(orch.my_id, ["B"])
    assert "B" in mr._next_hop

@test("MR09. Max TTL configurable")
def _():
    mr = MeshRouter(NetworkManager(BridNetOrchestrator("X")))
    mr.max_ttl = 10
    assert mr.max_ttl == 10

@test("MR10. Route to self → no hops")
def _():
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    mr = MeshRouter(nm)
    assert mr._estimate_hops(orch.my_id) == 0

# ═══════════════════════════════════════
# PHASE 6: FULL INTEGRATION (10)
# ═══════════════════════════════════════
print("\n\u2501\u2501\u2501 PHASE 6: FULL INTEGRATION \u2014 THE CRUCIBLE \u2501\u2501\u2501")

@test("FI01. Wire everything together")
def _():
    orch = BridNetOrchestrator("Айсен")
    nm = NetworkManager(orch)
    nm.ble = MagicMock()
    nm.ble.is_running = True
    nm.wifi = MagicMock()
    nm.wifi.is_running = True
    nm.dtn = orch.dtn_queue
    nm.heartbeat = Heartbeat(nm)
    mr = MeshRouter(nm)
    assert nm.ble.is_running
    assert nm.wifi.is_running

@test("FI02. QR → peer → route added → send possible")
def _():
    orch = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    ok, pid, _ = orch.scan_peer_qr(artem.get_my_qr_data())
    assert ok

    nm = NetworkManager(orch)
    nm.dtn = orch.dtn_queue
    nm.update_route(pid, "ble", "AA:BB:CC:DD:EE:FF", rtt=80.0)
    best = nm._best_route(pid)
    assert best.transport == "ble"

@test("FI03. Multi-transport peer → best wins")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=150.0)
    nm.update_route("p", "wifi", "1.2.3.4:7780", rtt=20.0)
    nm.update_route("p", "tor", "xyz.onion", rtt=800.0)
    assert nm._best_route("p").transport == "wifi"

@test("FI04. WiFi fails → BLE route still works")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "wifi", "1.2.3.4", rtt=20.0)
    nm.update_route("p", "ble", "AA:BB", rtt=100.0)
    nm._routes["p"]["wifi"].failures = 10
    assert nm._best_route("p").transport == "ble"

@test("FI05. Heartbeat updates RTT in manager routes")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("p", "ble", "AA:BB", rtt=999.0)
    hb = Heartbeat(nm)

    txid = os.urandom(4)
    hb._pings[txid] = ("p", "ble", time.time() - 0.05)
    hb.handle_message("p", PONG_OP + txid, "ble")

    assert nm._routes["p"]["ble"].rtt < 200

@test("FI06. Router uses manager routes for direct send")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    nm.update_route("dest", "wifi", "1.2.3.4:7780", rtt=30.0)
    mr = MeshRouter(nm)
    info = mr.get_route_info("dest")
    assert info["direct"] == True
    assert len(info["transports"]) == 1

@test("FI07. 10 peers with different transports")
def _():
    nm = NetworkManager(BridNetOrchestrator("X"))
    transports = ["ble", "wifi", "ble", "wifi", "ble",
                   "wifi", "ble", "ble", "wifi", "ble"]
    for i, t in enumerate(transports):
        nm.update_route(f"p{i}", t, f"addr{i}", rtt=float(i*20))

    assert len(nm._routes) == 10
    status = nm.get_status()
    assert len(status["routes"]) == 10

@test("FI08. DTN fallback when no routes")
def _():
    from engine.dtn.message_queue import OfflineMessageQueue
    orch = BridNetOrchestrator("X")
    nm = NetworkManager(orch)
    nm.dtn = OfflineMessageQueue()
    nm._store_dtn("unreachable", b"data")
    assert len(nm.dtn.get_all_pending()) == 1

@test("FI09. Complete flow: QR → offline → DTN → discover → route")
def _():
    orch = BridNetOrchestrator("Айсен")
    artem = BridNetOrchestrator("Артём")
    ok, pid, _ = orch.scan_peer_qr(artem.get_my_qr_data())
    assert ok

    nm = NetworkManager(orch)
    nm.dtn = orch.dtn_queue

    # Send message while peer offline → queued in DTN
    orch.send_message(pid, "Привет!")
    q = orch.dtn_queue.get_queue_stats()
    assert q["queued"] >= 1

    # Peer discovered → route added in manager
    nm.update_route(pid, "ble", "AA:BB:CC:DD:EE:FF", rtt=80.0)
    assert pid in nm._routes

    # Orchestrator auto-delivers on peer_discovered
    result = orch.on_ble_peer_discovered(pid, "AA:BB:CC:DD:EE:FF", -60)
    delivered = result.get("messages_delivered", 0)
    assert delivered >= 1

@test("FI10. System status combines everything")
def _():
    orch = BridNetOrchestrator("Айсен")
    nm = NetworkManager(orch)
    nm.dtn = orch.dtn_queue
    nm.update_route("p1", "ble", "AA:BB", rtt=50.0)
    nm.update_route("p2", "wifi", "1.2.3.4:7780", rtt=20.0)

    status = nm.get_status()
    orch_status = orch.get_status()

    assert status["running"] == False
    assert len(status["routes"]) == 2
    assert orch_status["my_name"] == "Айсен"

# ═══ GRAND REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 66)
if E:
    print(f"  \u274c MISSION FAILED: {P}/{total} passed in {dt:.2f}s")
    print(f"  CASUALTIES ({F}):")
    for e in E: print(f"    \U0001f480 {e}")
    print()
    print(f"  Drop and give me 20. Then fix the bugs.")
else:
    print(f"  \U0001f1fa\U0001f1f8 ALL {total}/{total} PASSED in {dt:.2f}s")
    print()
    print(f"  \U0001f3d6\ufe0f  Phase 1: Transport Route \u2014 routing primitives")
    print(f"  \U0001f4e1 Phase 2: Network Manager \u2014 unified send + failover")
    print(f"  \U0001f4f6 Phase 3: WiFi Bridge \u2014 mDNS + TCP")
    print(f"  \U0001f493 Phase 4: Heartbeat \u2014 ping/pong RTT")
    print(f"  \U0001f5fa\ufe0f  Phase 5: Mesh Router \u2014 multi-hop BFS")
    print(f"  \U0001f525 Phase 6: Full Integration \u2014 the crucible")
    print()
    print(f"  HOOYAH! You're a Navy SEAL of networking. \U0001f3d6\ufe0f")
print("=" * 66)
