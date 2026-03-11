"""
BridNet — Unified Network Manager (v2)
Orchestrates all transports: BLE, WiFi, DTN, DHT, LoRa, Tor.
Auto-failover by RTT. One send() for everything.

Replaces old mesh_manager.py with clean imports:
  BLEBridge, WiFiBridge, DTN Store, DHT, Heartbeat
"""
import asyncio
import logging
import time
from typing import Optional, Dict, List, Callable

logger = logging.getLogger("bridnet.manager")

# Transport priority + timeout for failover
FAILOVER_CHAIN = [
    ("wifi",  0.1),   # WiFi first, 100ms timeout
    ("ble",   2.0),   # BLE second, 2s timeout
    ("tcp",   5.0),   # TCP relay, 5s
    ("lora",  8.0),   # LoRa, 8s
    ("tor",  10.0),   # Tor last resort, 10s
]


class TransportRoute:
    """A single transport route to a peer."""
    __slots__ = ("transport", "address", "rtt", "last_seen", "failures")

    def __init__(self, transport: str, address: str, rtt: float = 999.0):
        self.transport = transport
        self.address = address
        self.rtt = rtt
        self.last_seen = time.time()
        self.failures = 0

    def score(self) -> float:
        """Lower = better. Combines RTT + failure penalty."""
        return self.rtt + (self.failures * 100)


class NetworkManager:
    """
    Unified network layer. One send(peer_id, data) → auto-selects transport.

    Components:
      - BLEBridge: Bluetooth scan/send/receive
      - WiFiBridge: mDNS discovery + TCP send/receive
      - DTN Store: offline store-carry-forward
      - DHT: Kademlia peer discovery
      - Heartbeat: ping/pong keep-alive
    """

    def __init__(self, orchestrator):
        self.orch = orchestrator
        self._running = False

        # Transport bridges (injected)
        self.ble = None       # BLEBridge instance
        self.wifi = None      # WiFiBridge instance
        self.dtn = None       # DTN store (from orchestrator)
        self.dht = None       # DHT instance
        self.heartbeat = None # Heartbeat instance

        # Routing table: peer_id → {transport_name: TransportRoute}
        self._routes: Dict[str, Dict[str, TransportRoute]] = {}

        # Background tasks
        self._tasks: List[asyncio.Task] = []

        # Stats
        self.stats = {
            "tx": 0, "rx": 0,
            "tx_bytes": 0, "rx_bytes": 0,
            "failovers": 0, "dtn_stores": 0,
        }

    # ═══════════════════════════════════════
    # LIFECYCLE
    # ═══════════════════════════════════════

    async def start(self):
        """Start all transports + background loops."""
        self._running = True
        logger.info("NetworkManager starting...")

        results = await asyncio.gather(
            self._start_ble(),
            self._start_wifi(),
            self._start_heartbeat(),
            return_exceptions=True,
        )

        for name, res in zip(["BLE", "WiFi", "Heartbeat"], results):
            if isinstance(res, Exception):
                logger.warning(f"{name} start failed: {res}")
            else:
                logger.info(f"{name} OK ✅")

        # Background maintenance
        self._tasks = [
            asyncio.create_task(self._cleanup_loop()),
            asyncio.create_task(self._dtn_check_loop()),
        ]

        logger.info("NetworkManager started ✅")

    async def stop(self):
        """Stop everything gracefully."""
        self._running = False
        for t in self._tasks:
            t.cancel()

        if self.ble:
            await self.ble.stop()
        if self.wifi:
            await self.wifi.stop()

        logger.info("NetworkManager stopped")

    async def _start_ble(self):
        if self.ble:
            await self.ble.start()

    async def _start_wifi(self):
        if self.wifi:
            await self.wifi.start()

    async def _start_heartbeat(self):
        if self.heartbeat:
            await self.heartbeat.start()

    # ═══════════════════════════════════════
    # UNIFIED SEND — THE CORE METHOD
    # ═══════════════════════════════════════

    async def send(self, peer_id: str, data: bytes) -> dict:
        """
        Send data to peer. Auto-selects best transport.
        Falls back through FAILOVER_CHAIN.
        If all fail → store in DTN queue.

        Returns: {ok, transport, rtt, dtn_stored}
        """
        self.stats["tx"] += 1
        self.stats["tx_bytes"] += len(data)

        # Try best route first
        best = self._best_route(peer_id)
        if best:
            ok = await self._send_via(peer_id, data, best.transport, best.address)
            if ok:
                return {"ok": True, "transport": best.transport,
                        "rtt": best.rtt, "dtn_stored": False}

        # Failover chain
        for transport, timeout in FAILOVER_CHAIN:
            if best and transport == best.transport:
                continue  # already tried
            route = self._get_route(peer_id, transport)
            if not route:
                continue

            try:
                ok = await asyncio.wait_for(
                    self._send_via(peer_id, data, transport, route.address),
                    timeout=timeout,
                )
                if ok:
                    self.stats["failovers"] += 1
                    return {"ok": True, "transport": transport,
                            "rtt": route.rtt, "dtn_stored": False}
            except asyncio.TimeoutError:
                logger.debug(f"Timeout {transport} → {peer_id[:8]}")
                if route:
                    route.failures += 1

        # All failed → DTN store
        logger.info(f"All transports failed → DTN store for {peer_id[:8]}")
        self._store_dtn(peer_id, data)
        return {"ok": False, "transport": "dtn", "rtt": -1, "dtn_stored": True}

    async def _send_via(self, peer_id: str, data: bytes,
                         transport: str, address: str) -> bool:
        """Send via specific transport."""
        try:
            if transport == "ble" and self.ble:
                return await self.ble.send_to_peer(address, data)
            elif transport == "wifi" and self.wifi:
                return await self.wifi.send(address, data)
            elif transport == "tcp":
                return await self._tcp_send(address, data)
            elif transport == "lora":
                return False  # stub
            elif transport == "tor":
                return False  # stub
            return False
        except Exception as e:
            logger.debug(f"Send via {transport} failed: {e}")
            return False

    async def _tcp_send(self, address: str, data: bytes) -> bool:
        """Direct TCP send for relay/DHT discovered peers."""
        try:
            host, port = address.rsplit(":", 1)
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, int(port)), timeout=5.0,
            )
            import struct
            writer.write(struct.pack(">I", len(data)) + data)
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            return True
        except Exception:
            return False

    def _store_dtn(self, peer_id: str, data: bytes):
        """Store message in DTN queue for later delivery."""
        if self.dtn:
            self.dtn.enqueue(
                recipient_id=peer_id,
                encrypted_payload=data,
            )
            self.stats["dtn_stores"] += 1

    # ═══════════════════════════════════════
    # ROUTING TABLE
    # ═══════════════════════════════════════

    def update_route(self, peer_id: str, transport: str,
                     address: str, rtt: float = 0.0):
        """Add or update a route to a peer."""
        if peer_id not in self._routes:
            self._routes[peer_id] = {}
        route = self._routes[peer_id].get(transport)
        if route:
            route.address = address
            route.rtt = rtt
            route.last_seen = time.time()
            route.failures = 0
        else:
            self._routes[peer_id][transport] = TransportRoute(transport, address, rtt)

    def remove_route(self, peer_id: str, transport: str):
        """Remove a specific route."""
        if peer_id in self._routes:
            self._routes[peer_id].pop(transport, None)

    def _best_route(self, peer_id: str) -> Optional[TransportRoute]:
        """Get best route by score (lowest RTT + fewest failures)."""
        routes = self._routes.get(peer_id, {})
        if not routes:
            return None
        return min(routes.values(), key=lambda r: r.score())

    def _get_route(self, peer_id: str, transport: str) -> Optional[TransportRoute]:
        return self._routes.get(peer_id, {}).get(transport)

    def get_peer_routes(self, peer_id: str) -> List[dict]:
        """Get all routes for a peer."""
        routes = self._routes.get(peer_id, {})
        return sorted(
            [{"transport": r.transport, "address": r.address,
              "rtt": r.rtt, "score": r.score(), "failures": r.failures}
             for r in routes.values()],
            key=lambda x: x["score"],
        )

    # ═══════════════════════════════════════
    # RECEIVE HANDLERS
    # ═══════════════════════════════════════

    def on_ble_message(self, sender_id: str, data: bytes):
        """Called by BLEBridge when message arrives."""
        self.stats["rx"] += 1
        self.stats["rx_bytes"] += len(data)
        self.orch.on_message_received(sender_id, data)

    def on_wifi_message(self, sender_id: str, data: bytes):
        """Called by WiFiBridge when message arrives."""
        self.stats["rx"] += 1
        self.stats["rx_bytes"] += len(data)
        self.orch.on_message_received(sender_id, data)

    def on_peer_discovered(self, peer_id: str, transport: str,
                           address: str, rssi: int = -70):
        """Unified peer discovery from any transport."""
        self.update_route(peer_id, transport, address)
        self.orch.on_ble_peer_discovered(peer_id, address, rssi)

    # ═══════════════════════════════════════
    # BACKGROUND LOOPS
    # ═══════════════════════════════════════

    async def _cleanup_loop(self):
        """Remove stale routes every 5 minutes."""
        while self._running:
            await asyncio.sleep(300)
            now = time.time()
            for peer_id in list(self._routes.keys()):
                stale = [t for t, r in self._routes[peer_id].items()
                         if now - r.last_seen > 600]
                for t in stale:
                    del self._routes[peer_id][t]
                if not self._routes[peer_id]:
                    del self._routes[peer_id]

    async def _dtn_check_loop(self):
        """Periodically try to deliver DTN messages to online peers."""
        while self._running:
            await asyncio.sleep(30)
            if not self.dtn:
                continue
            for peer_id in list(self._routes.keys()):
                pending = self.dtn.get_pending_for(peer_id)
                if pending:
                    best = self._best_route(peer_id)
                    if best and best.rtt < 500:
                        for msg in pending:
                            self.dtn.mark_sending(msg.msg_id)
                            ok = await self._send_via(
                                peer_id, msg.encrypted_payload,
                                best.transport, best.address,
                            )
                            if ok:
                                self.dtn.mark_delivered(msg.msg_id)
                            else:
                                self.dtn.db.execute(
                                    "UPDATE offline_queue SET status=0 WHERE msg_id=?",
                                    (msg.msg_id,),
                                )
                                self.dtn.db.commit()
                                break

    # ═══════════════════════════════════════
    # STATUS
    # ═══════════════════════════════════════

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "stats": dict(self.stats),
            "routes": {
                pid: self.get_peer_routes(pid)
                for pid in self._routes
            },
            "transports": {
                "ble": self.ble.is_running if self.ble else False,
                "wifi": self.wifi.is_running if self.wifi and hasattr(self.wifi, 'is_running') else False,
            },
        }
