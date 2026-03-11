"""
BridNet — Real BLE Mesh Networking
GATT server/client + mesh packet protocol + fragmentation.
Uses bleak (client) + bless (server).
"""
import struct
import hashlib
import time
import os
import asyncio
from typing import Dict, List, Optional, Callable

SERVICE_UUID = "12345678-1234-1234-1234-123456789abc"
CHAR_UUID = "12345678-1234-1234-1234-123456789abd"


class MeshScanner:
    """BLE scanner for discovering nearby BridNet peers."""

    def __init__(self):
        self.peers: Dict[str, dict] = {}

    async def scan(self, duration: float = 5.0) -> Dict[str, dict]:
        """Scan for BLE devices with BRID- prefix."""
        try:
            from bleak import BleakScanner
            devices = await BleakScanner.discover(duration)
            for d in devices:
                if d.name and d.name.startswith("BRID-"):
                    self.peers[d.address] = {
                        "name": d.name,
                        "rssi": d.rssi,
                        "last_seen": time.time(),
                    }
        except ImportError:
            pass  # bleak not installed — stub mode
        except Exception:
            pass
        return self.peers

    def get_peer(self, address: str) -> Optional[dict]:
        return self.peers.get(address)

    def clear_stale(self, max_age: float = 30.0):
        now = time.time()
        self.peers = {k: v for k, v in self.peers.items()
                      if now - v["last_seen"] < max_age}


class MeshReceiver:
    """BLE GATT server that receives incoming mesh packets."""

    def __init__(self, on_message: Callable[[bytes], None]):
        self.callback = on_message
        self.server = None
        self._buffer: Dict[bytes, List[bytes]] = {}  # msg_id -> chunks

    async def start(self, device_name: str = "BRID-User"):
        try:
            from bless import BlessServer, GATTCharacteristicProperties
            self.server = BlessServer(name=device_name)
            await self.server.add_new_service(SERVICE_UUID)
            await self.server.add_new_characteristic(
                SERVICE_UUID, CHAR_UUID,
                GATTCharacteristicProperties.write,
                None, self._on_write,
            )
            await self.server.start()
        except ImportError:
            pass
        except Exception:
            pass

    def _on_write(self, char, data):
        raw = bytes(data)
        if len(raw) < 12:
            return
        msg_id = raw[:8]
        idx = int.from_bytes(raw[8:10], 'big')
        total = int.from_bytes(raw[10:12], 'big')
        if msg_id not in self._buffer:
            self._buffer[msg_id] = [None] * total
        if idx < total:
            self._buffer[msg_id][idx] = raw
        if all(c is not None for c in self._buffer[msg_id]):
            assembled = Fragmenter.assemble(self._buffer.pop(msg_id))
            self.callback(assembled)

    async def stop(self):
        if self.server:
            await self.server.stop()


class MeshSender:
    """BLE GATT client that sends mesh packets."""

    async def send(self, address: str, data: bytes) -> bool:
        try:
            from bleak import BleakClient
            async with BleakClient(address) as client:
                await client.write_gatt_char(CHAR_UUID, data)
            return True
        except ImportError:
            return False
        except Exception:
            return False

    async def send_packet(self, address: str, packet: bytes) -> bool:
        msg_id = os.urandom(8)
        chunks = Fragmenter.split(msg_id, packet)
        for chunk in chunks:
            ok = await self.send(address, chunk)
            if not ok:
                return False
        return True


class Fragmenter:
    """Split/assemble large payloads for BLE MTU limits."""
    CHUNK_SIZE = 480  # 512 MTU - 32 byte header

    @staticmethod
    def split(msg_id: bytes, data: bytes) -> List[bytes]:
        chunks = []
        total = max(1, (len(data) + Fragmenter.CHUNK_SIZE - 1) // Fragmenter.CHUNK_SIZE)
        for i in range(total):
            offset = i * Fragmenter.CHUNK_SIZE
            chunk = data[offset:offset + Fragmenter.CHUNK_SIZE]
            header = msg_id[:8] + i.to_bytes(2, 'big') + total.to_bytes(2, 'big')
            chunks.append(header + chunk)
        return chunks

    @staticmethod
    def assemble(chunks: List[bytes]) -> bytes:
        chunks.sort(key=lambda c: int.from_bytes(c[8:10], 'big'))
        return b''.join(c[12:] for c in chunks)


class MeshPacket:
    """Binary mesh protocol packet format."""
    VERSION = 1
    TYPE_MESSAGE = 0x01
    TYPE_ACK = 0x02
    TYPE_KEY_EXCHANGE = 0x03
    TYPE_PEER_ANNOUNCE = 0x04

    @staticmethod
    def create(packet_type: int, sender_id: bytes, recipient_id: bytes,
               payload: bytes, ttl: int = 5) -> bytes:
        """
        Packet format:
        [1] version [1] type [1] ttl [8] sender_id [8] recipient_id
        [4] timestamp [2] payload_length [N] payload [32] SHA-256 hash
        """
        ts = int(time.time())
        header = struct.pack('>BBB8s8sIH',
            MeshPacket.VERSION,
            packet_type,
            min(ttl, 255),
            sender_id[:8],
            recipient_id[:8],
            ts,
            len(payload),
        )
        packet = header + payload
        packet_hash = hashlib.sha256(packet).digest()
        return packet + packet_hash

    @staticmethod
    def parse(data: bytes) -> Optional[dict]:
        if len(data) < 25 + 32:
            return None
        header = struct.unpack('>BBB8s8sIH', data[:25])
        payload = data[25:-32]
        received_hash = data[-32:]
        expected_hash = hashlib.sha256(data[:-32]).digest()
        return {
            "version": header[0],
            "type": header[1],
            "ttl": header[2],
            "sender_id": header[3],
            "recipient_id": header[4],
            "timestamp": header[5],
            "payload_length": header[6],
            "payload": payload,
            "valid": received_hash == expected_hash,
        }

    @staticmethod
    def create_ack(sender_id: bytes, original_hash: bytes) -> bytes:
        return MeshPacket.create(MeshPacket.TYPE_ACK, sender_id, b'\x00' * 8,
                                 original_hash[:32])

    @staticmethod
    def create_key_exchange(sender_id: bytes, public_key: bytes) -> bytes:
        return MeshPacket.create(MeshPacket.TYPE_KEY_EXCHANGE, sender_id,
                                 b'\xff' * 8, public_key)

    @staticmethod
    def create_announce(sender_id: bytes, name: str) -> bytes:
        return MeshPacket.create(MeshPacket.TYPE_PEER_ANNOUNCE, sender_id,
                                 b'\xff' * 8, name.encode('utf-8'))
