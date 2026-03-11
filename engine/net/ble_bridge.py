"""
BridNet — BLE Bridge: connects real Bluetooth to the Orchestrator.

This is the ONE FILE that makes 160 tests work on real hardware.
bleak (scanner/client) + bless (GATT server) → orchestrator callbacks.

Usage:
    from engine.orchestrator import BridNetOrchestrator
    from engine.net.ble_bridge import BLEBridge

    orch = BridNetOrchestrator("Айсен")
    bridge = BLEBridge(orch)
    await bridge.start()
    # Now BLE scanning + GATT server are running
    # Peers auto-discovered → messages auto-delivered
"""
import asyncio
import hashlib
import logging
import struct
import time
from typing import Optional, Callable

logger = logging.getLogger("bridnet.ble")

# ─── BridNet BLE Protocol Constants ───
BRIDNET_SERVICE_UUID  = "b71d0001-e7a1-4f2b-9c5d-8a6e3b1c0d2f"
BRIDNET_MSG_CHAR_UUID = "b71d0002-e7a1-4f2b-9c5d-8a6e3b1c0d2f"
BRIDNET_ID_CHAR_UUID  = "b71d0003-e7a1-4f2b-9c5d-8a6e3b1c0d2f"
BRIDNET_DEVICE_PREFIX = "BRID-"

# ─── Safe imports ───
try:
    from bleak import BleakScanner, BleakClient
    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import AdvertisementData
    HAS_BLEAK = True
except ImportError:
    HAS_BLEAK = False
    logger.warning("bleak not installed: pip install bleak")

try:
    from bless import (
        BlessServer,
        BlessGATTCharacteristic,
        GATTCharacteristicProperties,
        GATTAttributePermissions,
    )
    HAS_BLESS = True
except ImportError:
    HAS_BLESS = False
    logger.warning("bless not installed: pip install bless")


class BLEBridge:
    """
    Bridges real Bluetooth hardware to BridNetOrchestrator.

    Scanner (bleak):
        - Detects nearby BRID-* devices
        - Calls orchestrator.on_ble_peer_discovered()
        - Tracks peer RSSI for mesh map distance

    GATT Server (bless):
        - Advertises as BRID-{name}
        - Accepts incoming messages on MSG characteristic
        - Calls orchestrator.on_message_received()

    GATT Client (bleak):
        - Connects to discovered peers
        - Sends encrypted messages/queued DTN data
    """

    def __init__(self, orchestrator, scan_interval: float = 5.0,
                 scan_duration: float = 3.0):
        self.orch = orchestrator
        self.scan_interval = scan_interval
        self.scan_duration = scan_duration

        self._running = False
        self._scanner_task: Optional[asyncio.Task] = None
        self._server: Optional[object] = None  # BlessServer
        self._known_peers: dict = {}  # address → {peer_id, name, rssi, last_seen}
        self._lost_timeout = 30.0     # seconds before marking peer offline

        self.device_name = f"{BRIDNET_DEVICE_PREFIX}{orchestrator.my_name}"

        # Stats
        self.stats = {
            "scans": 0,
            "peers_found": 0,
            "messages_sent_ble": 0,
            "messages_received_ble": 0,
            "errors": 0,
        }

    # ═══════════════════════════════════════
    # START / STOP
    # ═══════════════════════════════════════

    async def start(self):
        """Start BLE scanner + GATT server."""
        if not HAS_BLEAK:
            raise RuntimeError(
                "bleak not installed. Run: pip install bleak\n"
                "Then ensure Bluetooth is ON in system settings."
            )
        self._running = True
        logger.info(f"BLE Bridge starting as '{self.device_name}'")

        # Start GATT server (if bless available)
        if HAS_BLESS:
            await self._start_gatt_server()
        else:
            logger.warning("bless not installed — receive disabled. pip install bless")

        # Start continuous scanning
        self._scanner_task = asyncio.create_task(self._scan_loop())
        logger.info("BLE Bridge started ✅")

    async def stop(self):
        """Stop everything gracefully."""
        self._running = False
        if self._scanner_task:
            self._scanner_task.cancel()
            try:
                await self._scanner_task
            except asyncio.CancelledError:
                pass

        if self._server and HAS_BLESS:
            try:
                await self._server.stop()
            except Exception as e:
                logger.error(f"Error stopping GATT server: {e}")

        # Mark all peers offline
        for addr, info in self._known_peers.items():
            if info.get("peer_id"):
                self.orch.on_ble_peer_lost(info["peer_id"])

        logger.info("BLE Bridge stopped")

    @property
    def is_running(self) -> bool:
        return self._running

    # ═══════════════════════════════════════
    # SCANNER: discover BridNet peers
    # ═══════════════════════════════════════

    async def _scan_loop(self):
        """Continuous BLE scanning loop."""
        logger.info(f"Scanner loop: {self.scan_duration}s scan / {self.scan_interval}s interval")

        while self._running:
            try:
                await self._do_scan()
                self._check_lost_peers()
                self.stats["scans"] += 1
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Scan error: {e}")
                self.stats["errors"] += 1

            await asyncio.sleep(self.scan_interval)

    async def _do_scan(self):
        """Single scan cycle with detection callback."""

        def on_detection(device: 'BLEDevice', adv: 'AdvertisementData'):
            """Called for every BLE advertisement detected."""
            if not self._is_bridnet_device(device, adv):
                return
            self._handle_peer_found(device, adv)

        # Scan with our service UUID filter
        scanner = BleakScanner(
            detection_callback=on_detection,
            service_uuids=[BRIDNET_SERVICE_UUID],
        )

        async with scanner:
            await asyncio.sleep(self.scan_duration)

    def _is_bridnet_device(self, device: 'BLEDevice', adv: 'AdvertisementData') -> bool:
        """Check if detected device is a BridNet peer."""
        # Method 1: Check device name prefix
        if device.name and device.name.startswith(BRIDNET_DEVICE_PREFIX):
            return True
        # Method 2: Check advertised service UUID
        if BRIDNET_SERVICE_UUID in (adv.service_uuids or []):
            return True
        return False

    def _handle_peer_found(self, device: 'BLEDevice', adv: 'AdvertisementData'):
        """Process a discovered BridNet peer."""
        address = device.address
        rssi = adv.rssi or -85
        name = "Unknown"

        if device.name and device.name.startswith(BRIDNET_DEVICE_PREFIX):
            name = device.name[len(BRIDNET_DEVICE_PREFIX):]

        # Extract peer_id from service data or derive from address
        peer_id = self._extract_peer_id(device, adv)

        # Track peer
        is_new = address not in self._known_peers
        self._known_peers[address] = {
            "peer_id": peer_id,
            "name": name,
            "rssi": rssi,
            "address": address,
            "last_seen": time.time(),
        }

        if is_new:
            self.stats["peers_found"] += 1
            logger.info(f"🆕 Peer found: {name} ({address}) RSSI={rssi}")

        # Notify orchestrator
        self.orch.on_ble_peer_discovered(
            peer_id=peer_id,
            ble_address=address,
            rssi=rssi,
        )

    def _extract_peer_id(self, device: 'BLEDevice', adv: 'AdvertisementData') -> str:
        """Extract BridNet peer_id from advertisement data."""
        # Try service_data first (preferred: contains actual node_id)
        if adv.service_data:
            for uuid, data in adv.service_data.items():
                if BRIDNET_SERVICE_UUID in uuid and len(data) >= 8:
                    return data[:16].hex() if len(data) >= 16 else data.hex().ljust(16, '0')

        # Fallback: derive from BLE address (less reliable but works for discovery)
        return hashlib.sha256(device.address.encode()).hexdigest()[:16]

    def _check_lost_peers(self):
        """Mark peers as offline if not seen recently."""
        now = time.time()
        lost = []
        for addr, info in self._known_peers.items():
            if now - info["last_seen"] > self._lost_timeout:
                lost.append(addr)
                if info.get("peer_id"):
                    self.orch.on_ble_peer_lost(info["peer_id"])
                    logger.info(f"📴 Peer lost: {info['name']} ({addr})")

        for addr in lost:
            del self._known_peers[addr]

    # ═══════════════════════════════════════
    # GATT SERVER: receive messages
    # ═══════════════════════════════════════

    async def _start_gatt_server(self):
        """Start BLE GATT server to receive messages."""
        logger.info(f"Starting GATT server as '{self.device_name}'")

        self._server = BlessServer(name=self.device_name)

        # Message receive characteristic (write-only)
        await self._server.add_new_service(BRIDNET_SERVICE_UUID)
        await self._server.add_new_characteristic(
            BRIDNET_SERVICE_UUID,
            BRIDNET_MSG_CHAR_UUID,
            GATTCharacteristicProperties.write
            | GATTCharacteristicProperties.write_without_response,
            None,
            GATTAttributePermissions.writeable,
        )

        # Identity characteristic (read-only: our node_id)
        await self._server.add_new_characteristic(
            BRIDNET_SERVICE_UUID,
            BRIDNET_ID_CHAR_UUID,
            GATTCharacteristicProperties.read,
            self.orch.my_id.encode('utf-8'),
            GATTAttributePermissions.readable,
        )

        # Wire up write handler
        self._server.write_request_func = self._on_gatt_write

        await self._server.start()
        logger.info("GATT server started ✅")

    def _on_gatt_write(self, characteristic: 'BlessGATTCharacteristic',
                       value: bytearray, **kwargs):
        """Called when another device writes data to us via BLE."""
        data = bytes(value)
        logger.debug(f"GATT write received: {len(data)} bytes")

        if str(characteristic.uuid) == BRIDNET_MSG_CHAR_UUID:
            self._handle_incoming_message(data)

    def _handle_incoming_message(self, data: bytes):
        """Process incoming BLE message through orchestrator."""
        try:
            from engine.net.real_ble import MeshPacket
            parsed = MeshPacket.parse(data)
            if not parsed or not parsed["valid"]:
                logger.warning("Invalid mesh packet received")
                self.stats["errors"] += 1
                return

            sender_id = parsed["sender_id"].hex()[:16]
            self.orch.on_message_received(sender_id, data)
            self.stats["messages_received_ble"] += 1
            logger.info(f"📩 Message received from {sender_id[:8]}...")

        except Exception as e:
            logger.error(f"Error processing incoming message: {e}")
            self.stats["errors"] += 1

    # ═══════════════════════════════════════
    # GATT CLIENT: send messages
    # ═══════════════════════════════════════

    async def send_to_peer(self, ble_address: str, data: bytes,
                           timeout: float = 10.0) -> bool:
        """
        Send data to a specific peer via BLE GATT write.
        Handles connection, fragmentation, and retry.
        """
        if not HAS_BLEAK:
            return False

        from engine.net.real_ble import Fragmenter

        try:
            async with BleakClient(ble_address, timeout=timeout) as client:
                if not client.is_connected:
                    logger.warning(f"Failed to connect to {ble_address}")
                    return False

                # Fragment if needed
                chunks = Fragmenter.split(
                    msg_id=hashlib.sha256(data).digest()[:8],
                    data=data,
                )

                for i, chunk in enumerate(chunks):
                    await client.write_gatt_char(
                        BRIDNET_MSG_CHAR_UUID,
                        chunk,
                        response=True,
                    )
                    logger.debug(f"Sent chunk {i+1}/{len(chunks)}")

                self.stats["messages_sent_ble"] += 1
                logger.info(f"📤 Sent {len(data)} bytes to {ble_address}")
                return True

        except Exception as e:
            logger.error(f"Send failed to {ble_address}: {e}")
            self.stats["errors"] += 1
            return False

    async def deliver_queued_messages(self, peer_id: str,
                                       ble_address: str) -> int:
        """
        Deliver all DTN-queued messages to a peer.
        Called after on_ble_peer_discovered confirms peer is in range.
        Returns number of successfully delivered messages.
        """
        pending = self.orch.dtn_queue.get_pending_for(peer_id)
        delivered = 0

        for msg in pending:
            self.orch.dtn_queue.mark_sending(msg.msg_id)

            success = await self.send_to_peer(ble_address, msg.encrypted_payload)

            if success:
                self.orch.dtn_queue.mark_delivered(msg.msg_id)
                self.orch.mesh_map.trigger_pulse(
                    self.orch.my_id, peer_id,
                    duration=0.8, color="#2ed573",
                )
                delivered += 1
                logger.info(f"✅ DTN message {msg.msg_id} delivered")
            else:
                # Reset to queued for retry
                self.orch.dtn_queue.db.execute(
                    "UPDATE offline_queue SET status=0 WHERE msg_id=?",
                    (msg.msg_id,),
                )
                self.orch.dtn_queue.db.commit()
                logger.warning(f"⚠️ DTN message {msg.msg_id} send failed, re-queued")

        return delivered

    # ═══════════════════════════════════════
    # STATUS
    # ═══════════════════════════════════════

    def get_status(self) -> dict:
        """Full BLE bridge status."""
        return {
            "running": self._running,
            "device_name": self.device_name,
            "has_bleak": HAS_BLEAK,
            "has_bless": HAS_BLESS,
            "gatt_server": self._server is not None,
            "known_peers": len(self._known_peers),
            "peers": [
                {
                    "name": info["name"],
                    "address": info["address"],
                    "rssi": info["rssi"],
                    "peer_id": info["peer_id"],
                    "last_seen_ago": round(time.time() - info["last_seen"], 1),
                }
                for info in self._known_peers.values()
            ],
            "stats": dict(self.stats),
        }


# ═══════════════════════════════════════
# STANDALONE RUN (for quick BLE testing)
# ═══════════════════════════════════════

async def _run_standalone():
    """Quick standalone test: scan for BridNet devices."""
    import sys
    sys.path.insert(0, ".")

    from engine.orchestrator import BridNetOrchestrator

    name = input("Your name (default: Test): ").strip() or "Test"
    orch = BridNetOrchestrator(name)
    bridge = BLEBridge(orch, scan_interval=5.0, scan_duration=3.0)

    # Wire up logging
    orch.on("on_peer_online", lambda p: print(f"  🟢 {p['info'].name} ONLINE"))
    orch.on("on_peer_offline", lambda p: print(f"  🔴 {p['info'].name} OFFLINE"))
    orch.on("on_message_delivered", lambda d: print(f"  ✅ Message {d['msg_id'][:8]} delivered"))

    print(f"\n{'='*50}")
    print(f"  BridNet BLE Bridge — {name}")
    print(f"  Device: {bridge.device_name}")
    print(f"  My ID: {orch.my_id[:8]}...")
    print(f"  Scanning every {bridge.scan_interval}s...")
    print(f"  Ctrl+C to stop")
    print(f"{'='*50}\n")

    try:
        await bridge.start()
        # Run forever
        while bridge.is_running:
            await asyncio.sleep(10)
            status = bridge.get_status()
            print(f"  📡 Scans: {status['stats']['scans']} | "
                  f"Peers: {status['known_peers']} | "
                  f"Sent: {status['stats']['messages_sent_ble']} | "
                  f"Received: {status['stats']['messages_received_ble']}")
    except KeyboardInterrupt:
        print("\n  Stopping...")
    finally:
        await bridge.stop()
        print("  Done. 👋")


if __name__ == "__main__":
    # Quick test: python engine/net/ble_bridge.py
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(_run_standalone())
