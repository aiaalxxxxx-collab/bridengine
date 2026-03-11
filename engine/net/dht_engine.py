"""BridEngine DHT Engine — STUN + Kademlia bootstrap."""
import socket
import struct
import os
import hashlib
import logging

log = logging.getLogger("net.dht_engine")

STUN_SERVERS = [
    ("stun.l.google.com", 19302),
    ("stun1.l.google.com", 19302),
]

MAGIC_COOKIE = 0x2112A442


def stun_request(server=None):
    """Send STUN binding request to discover public IP:port."""
    if server is None:
        server = STUN_SERVERS[0]
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(3)
        txn_id = os.urandom(12)
        # STUN Binding Request
        msg = struct.pack(">HHI", 0x0001, 0, MAGIC_COOKIE) + txn_id
        sock.sendto(msg, server)
        data, _ = sock.recvfrom(1024)
        sock.close()
        # Parse mapped address (simplified)
        if len(data) > 20:
            port = struct.unpack(">H", data[26:28])[0] ^ 0x2112
            cookie_bytes = struct.pack(">I", MAGIC_COOKIE)
            ip = ".".join(
                str(b ^ c) for b, c in zip(data[28:32], cookie_bytes)
            )
            return ip, port
    except Exception:
        pass
    return None


class DHTNode:
    def __init__(self, node_id=None):
        self.id = node_id or os.urandom(20)
        self.buckets = {}
        self.data = {}

    def distance(self, a: bytes, b: bytes) -> int:
        return int.from_bytes(
            bytes(x ^ y for x, y in zip(a, b)), "big"
        )

    def store(self, key: bytes, value: bytes):
        self.data[key] = value

    def lookup(self, key: bytes):
        return self.data.get(key)

    def find_closest(self, target: bytes, count=8):
        all_nodes = []
        for bucket in self.buckets.values():
            all_nodes.extend(bucket)
        all_nodes.sort(key=lambda n: self.distance(n, target))
        return all_nodes[:count]
