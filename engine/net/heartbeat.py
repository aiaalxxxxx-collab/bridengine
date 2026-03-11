"""
BridNet — Heartbeat: ping/pong keep-alive for all transports.
Measures RTT, detects dead peers, updates routing table.
"""
import asyncio
import hashlib
import logging
import os
import struct
import time
from typing import Dict, Optional

logger = logging.getLogger("bridnet.heartbeat")

PING_OP = b'\x01'
PONG_OP = b'\x02'
PING_INTERVAL = 30
DEAD_TIMEOUT = 90


class Heartbeat:
    def __init__(self, manager):
        self.manager = manager
        self._running = False
        self._pings: Dict[bytes, tuple] = {}
        self._last_pong: Dict[str, float] = {}
        self.stats = {"pings_sent": 0, "pongs_received": 0, "timeouts": 0}

    async def start(self):
        self._running = True
        asyncio.create_task(self._ping_loop())
        logger.info("Heartbeat started")

    async def stop(self):
        self._running = False

    async def _ping_loop(self):
        while self._running:
            await asyncio.sleep(PING_INTERVAL)
            for peer_id, routes in self.manager._routes.items():
                for transport, route in routes.items():
                    txid = os.urandom(4)
                    self._pings[txid] = (peer_id, transport, time.time())
                    try:
                        await self.manager._send_via(
                            peer_id, PING_OP + txid, transport, route.address,
                        )
                        self.stats["pings_sent"] += 1
                    except Exception:
                        pass
            self._check_dead()

    def handle_message(self, sender_id: str, data: bytes,
                       transport: str) -> bool:
        if len(data) < 5:
            return False

        if data[0:1] == PING_OP and len(data) >= 5:
            txid = data[1:5]
            pong_data = PONG_OP + txid
            try:
                asyncio.create_task(
                    self.manager._send_via(sender_id, pong_data, transport, "")
                )
            except RuntimeError:
                pass  # no event loop (sync test)
            return True

        if data[0:1] == PONG_OP and len(data) >= 5:
            txid = data[1:5]
            if txid in self._pings:
                peer_id, orig_transport, send_time = self._pings.pop(txid)
                rtt = (time.time() - send_time) * 1000
                self._last_pong[peer_id] = time.time()
                route = self.manager._get_route(peer_id, orig_transport)
                if route:
                    route.rtt = route.rtt * 0.7 + rtt * 0.3 if route.rtt < 900 else rtt
                    route.last_seen = time.time()
                    route.failures = 0
                self.stats["pongs_received"] += 1
            return True

        return False

    def _check_dead(self):
        now = time.time()
        for peer_id, last in list(self._last_pong.items()):
            if now - last > DEAD_TIMEOUT:
                self.manager.orch.on_ble_peer_lost(peer_id)
                del self._last_pong[peer_id]
                self.stats["timeouts"] += 1

    def get_stats(self) -> dict:
        return {
            "stats": dict(self.stats),
            "active_pings": len(self._pings),
            "tracked_peers": len(self._last_pong),
        }
