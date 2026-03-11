"""
BridNet — WiFi Bridge: mDNS discovery + TCP messaging.
Parallel to BLEBridge but for local WiFi networks.
Uses AsyncZeroconf to avoid EventLoopBlocked inside asyncio.run().
"""
import asyncio
import logging
import struct
import socket
import time
from typing import Optional, Dict

logger = logging.getLogger("bridnet.wifi")

BRIDNET_MDNS_SERVICE = "_bridnet._tcp.local."
BRIDNET_TCP_PORT = 7780

try:
    from zeroconf import ServiceInfo, ServiceStateChange
    from zeroconf.asyncio import AsyncZeroconf, AsyncServiceBrowser, AsyncServiceInfo
    HAS_ZEROCONF = True
except ImportError:
    HAS_ZEROCONF = False


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class WiFiBridge:
    def __init__(self, orchestrator, port: int = BRIDNET_TCP_PORT):
        self.orch = orchestrator
        self.port = port
        self._running = False
        self._server = None
        self._aiozc = None       # AsyncZeroconf
        self._browser = None
        self._service_info = None
        self._peers: Dict[str, dict] = {}
        self.stats = {
            "messages_sent": 0, "messages_received": 0,
            "peers_found": 0, "errors": 0,
        }

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self):
        self._running = True
        self._server = await asyncio.start_server(
            self._handle_connection, "0.0.0.0", self.port,
        )
        logger.info(f"WiFi TCP server on port {self.port}")
        if HAS_ZEROCONF:
            await self._start_mdns()
        else:
            logger.warning("zeroconf not installed: pip install zeroconf")
        logger.info("WiFi Bridge started")

    async def stop(self):
        self._running = False
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        if self._aiozc:
            try:
                await self._aiozc.async_unregister_all_services()
                await self._aiozc.async_close()
            except Exception:
                pass
        logger.info("WiFi Bridge stopped")

    async def _start_mdns(self):
        ip = get_local_ip()
        self._aiozc = AsyncZeroconf()
        self._service_info = ServiceInfo(
            BRIDNET_MDNS_SERVICE,
            f"BRID-{self.orch.my_name}.{BRIDNET_MDNS_SERVICE}",
            addresses=[socket.inet_aton(ip)],
            port=self.port,
            properties={
                "id": self.orch.my_id,
                "name": self.orch.my_name,
                "ver": "1",
            },
        )
        await self._aiozc.async_register_service(self._service_info)
        self._browser = AsyncServiceBrowser(
            self._aiozc.zeroconf, BRIDNET_MDNS_SERVICE,
            handlers=[self._on_service_state_change],
        )
        logger.info(f"mDNS registered: BRID-{self.orch.my_name} @ {ip}:{self.port}")

    def _on_service_state_change(self, zeroconf, service_type, name, state_change):
        if state_change == ServiceStateChange.Added:
            asyncio.ensure_future(self._resolve_service(zeroconf, service_type, name))
        elif state_change == ServiceStateChange.Updated:
            asyncio.ensure_future(self._resolve_service(zeroconf, service_type, name))

    async def _resolve_service(self, zeroconf, service_type, name):
        info = AsyncServiceInfo(service_type, name)
        if await info.async_request(zeroconf, 3000):
            self._on_mdns_peer(info)

    def _on_mdns_peer(self, info):
        props = info.properties
        if not props:
            return
        peer_id = props.get(b"id", b"").decode()
        name = props.get(b"name", b"").decode()
        ip = socket.inet_ntoa(info.addresses[0]) if info.addresses else None
        port = info.port
        if not ip or peer_id == self.orch.my_id:
            return
        is_new = ip not in self._peers
        self._peers[ip] = {
            "peer_id": peer_id, "name": name, "port": port,
            "ip": ip, "last_seen": time.time(),
        }
        if is_new:
            self.stats["peers_found"] += 1
            print(f"  🆕 WiFi peer: {name} @ {ip}:{port}")
        self.orch.on_ble_peer_discovered(
            peer_id=peer_id, ble_address=f"{ip}:{port}", rssi=-30,
        )

    async def send(self, address: str, data: bytes, timeout: float = 5.0) -> bool:
        try:
            if ":" in address:
                host, port = address.rsplit(":", 1)
                port = int(port)
            else:
                host, port = address, self.port
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=timeout,
            )
            writer.write(struct.pack(">I", len(data)) + data)
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            self.stats["messages_sent"] += 1
            return True
        except Exception as e:
            logger.debug(f"WiFi send to {address} failed: {e}")
            self.stats["errors"] += 1
            return False

    async def _handle_connection(self, reader, writer):
        addr = writer.get_extra_info("peername")
        try:
            header = await asyncio.wait_for(reader.readexactly(4), timeout=10.0)
            length = struct.unpack(">I", header)[0]
            if length > 1024 * 1024:
                return
            data = await asyncio.wait_for(reader.readexactly(length), timeout=30.0)
            self.stats["messages_received"] += 1
            sender_id = self._ip_to_peer_id(addr[0]) if addr else None
            if sender_id:
                self.orch.on_message_received(sender_id, data)
            print(f"  📩 Received {len(data)} bytes from {addr[0] if addr else '?'}")
        except Exception as e:
            logger.debug(f"WiFi receive from {addr} failed: {e}")
            self.stats["errors"] += 1
        finally:
            try:
                writer.close()
            except Exception:
                pass

    def _ip_to_peer_id(self, ip: str) -> Optional[str]:
        peer = self._peers.get(ip)
        return peer["peer_id"] if peer else None

    def get_status(self) -> dict:
        return {
            "running": self._running, "port": self.port,
            "local_ip": get_local_ip(), "has_zeroconf": HAS_ZEROCONF,
            "known_peers": len(self._peers),
            "peers": [
                {"name": p["name"], "ip": p["ip"], "port": p["port"]}
                for p in self._peers.values()
            ],
            "stats": dict(self.stats),
        }


# ═══════════════════════════════════════
# STANDALONE RUN
# ═══════════════════════════════════════

async def _run_standalone():
    import sys, argparse
    sys.path.insert(0, ".")

    from engine.orchestrator import BridNetOrchestrator

    parser = argparse.ArgumentParser(description="BridNet WiFi Bridge")
    parser.add_argument("--name", default="Test", help="Your display name")
    parser.add_argument("--port", type=int, default=7780, help="TCP port")
    args = parser.parse_args()

    orch = BridNetOrchestrator(args.name)
    bridge = WiFiBridge(orch, port=args.port)
    ip = get_local_ip()

    print(f"\n{'='*50}")
    print(f"  BridNet WiFi Bridge — {args.name}")
    print(f"  Local IP: {ip}")
    print(f"  TCP Port: {args.port}")
    print(f"  My ID:    {orch.my_id[:16]}...")
    print(f"  zeroconf: {'YES' if HAS_ZEROCONF else 'NO — pip install zeroconf'}")
    print(f"  Ctrl+C to stop")
    print(f"{'='*50}\n")

    try:
        await bridge.start()
        print(f"  ✅ TCP server listening on 0.0.0.0:{args.port}")
        if HAS_ZEROCONF:
            print(f"  ✅ mDNS registered: BRID-{args.name}")
        else:
            print(f"  ⚠️  mDNS disabled (pip install zeroconf)")
        print(f"  📡 Waiting for peers...\n")

        while bridge.is_running:
            await asyncio.sleep(10)
            status = bridge.get_status()
            p = status["known_peers"]
            s = status["stats"]
            print(f"  📶 Peers: {p} | "
                  f"Sent: {s['messages_sent']} | "
                  f"Recv: {s['messages_received']} | "
                  f"Found: {s['peers_found']}")
    except KeyboardInterrupt:
        print("\n  Stopping...")
    finally:
        await bridge.stop()
        print("  Done. 👋")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(_run_standalone())
