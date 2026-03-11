"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE XIII — BEYOND REALM (Bosses 81-88)                    ║
║  Dead Drop, Walkie-Talkie, SOS, Mesh Rooms, Mesh Map,       ║
║  Sneakernet, Peer Trust, Relay Gamification                  ║
╚══════════════════════════════════════════════════════════════╝
"""
import pathlib
BASE = pathlib.Path(".")
results = []

def boss(num, name, hp):
    def decorator(fn):
        def wrapper():
            print(f"\n⚔️  BOSS {num}: {name} (HP {hp})")
            try:
                fn()
                results.append((num, name, "✅ DEFEATED"))
                print(f"  🏆 BOSS {num} DEFEATED!")
            except Exception as e:
                results.append((num, name, f"❌ {e}"))
                print(f"  💀 BOSS {num} SURVIVED: {e}")
        return wrapper
    return decorator


@boss(81, "DEAD DROP MODE", 3)
def boss81():
    p = BASE / "engine" / "beyond" / "deaddrop.py"
    code = """\"\"\"\"Dead Drop — GPS-tagged encrypted message drops, spy-mode geocache.\"\"\"
import os, time, math

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000; p = math.pi/180
    a = math.sin((lat2-lat1)*p/2)**2 + math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2
    return 2*R*math.asin(math.sqrt(a))


class DeadDrop:
    def __init__(self, lat, lon, payload, radius=50, ttl=86400, creator=None):
        self.id = os.urandom(8)
        self.lat = lat
        self.lon = lon
        self.payload = payload  # encrypted
        self.radius = radius  # meters
        self.ttl = ttl
        self.creator = creator
        self.ts = time.time()
        self.collected_by = []

    @property
    def expired(self):
        return time.time() - self.ts > self.ttl

    def can_collect(self, lat, lon):
        dist = haversine(self.lat, self.lon, lat, lon)
        return dist <= self.radius and not self.expired

    def collect(self, peer_id, lat, lon):
        if self.can_collect(lat, lon) and peer_id not in self.collected_by:
            self.collected_by.append(peer_id)
            return self.payload
        return None


class DeadDropManager:
    def __init__(self):
        self._drops = {}

    def place(self, lat, lon, payload, radius=50, ttl=86400, creator=None):
        dd = DeadDrop(lat, lon, payload, radius, ttl, creator)
        self._drops[dd.id] = dd
        return dd

    def nearby(self, lat, lon, max_radius=1000):
        results = []
        for dd in self._drops.values():
            if not dd.expired:
                dist = haversine(lat, lon, dd.lat, dd.lon)
                if dist <= max_radius:
                    results.append((dd, dist))
        return sorted(results, key=lambda x: x[1])

    def cleanup(self):
        self._drops = {k: v for k, v in self._drops.items() if not v.expired}
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  DeadDrop: GPS place/collect, radius 50m, TTL 24h, spy geocache")


@boss(82, "WALKIE-TALKIE", 2)
def boss82():
    p = BASE / "engine" / "beyond" / "walkie.py"
    code = """\"\"\"\"Walkie-Talkie — push-to-talk over mesh.\"\"\"
import time, os


class WalkieTalkie:
    def __init__(self, my_id):
        self.my_id = my_id
        self.channel = None
        self.transmitting = False
        self._start = 0

    def join_channel(self, channel_id):
        self.channel = channel_id

    def leave_channel(self):
        self.channel = None
        self.transmitting = False

    def push(self):
        self.transmitting = True
        self._start = time.time()

    def release(self) -> float:
        self.transmitting = False
        duration = time.time() - self._start
        return duration

    @property
    def duration(self):
        if not self.transmitting: return 0
        return time.time() - self._start


class WalkieChannel:
    def __init__(self, name):
        self.id = os.urandom(8)
        self.name = name
        self.members = set()
        self.active_speaker = None

    def join(self, peer_id):
        self.members.add(peer_id)

    def leave(self, peer_id):
        self.members.discard(peer_id)
        if self.active_speaker == peer_id:
            self.active_speaker = None

    def claim(self, peer_id):
        if self.active_speaker is None:
            self.active_speaker = peer_id
            return True
        return False

    def release(self, peer_id):
        if self.active_speaker == peer_id:
            self.active_speaker = None
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Walkie: push-to-talk, channels, claim/release speaker lock")


@boss(83, "EMERGENCY SOS", 2)
def boss83():
    p = BASE / "engine" / "beyond" / "sos.py"
    code = """\"\"\"\"Emergency SOS — panic broadcast, GPS, auto-repeat, override DND.\"\"\"
import os, time


class SOSBeacon:
    REPEAT_INTERVAL = 30  # seconds

    def __init__(self, sender, lat=None, lon=None, message="EMERGENCY SOS"):
        self.id = os.urandom(8)
        self.sender = sender
        self.lat = lat
        self.lon = lon
        self.message = message
        self.ts = time.time()
        self.active = True
        self.repeat_count = 0

    def should_repeat(self):
        if not self.active: return False
        return time.time() - self.ts > self.REPEAT_INTERVAL * (self.repeat_count + 1)

    def repeat(self):
        self.repeat_count += 1
        return {
            "type": "SOS", "sender": self.sender,
            "lat": self.lat, "lon": self.lon,
            "message": self.message, "repeat": self.repeat_count,
            "override_dnd": True,
        }

    def cancel(self):
        self.active = False
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  SOS: broadcast all peers, GPS, auto-repeat 30s, override DND")


@boss(84, "MESH CHAT ROOMS", 3)
def boss84():
    p = BASE / "engine" / "beyond" / "meshrooms.py"
    code = """\"\"\"\"Mesh Chat Rooms — location-based ephemeral rooms.\"\"\"
import os, time, math


class MeshRoom:
    def __init__(self, name, lat, lon, radius=500, creator=None):
        self.id = os.urandom(8)
        self.name = name
        self.lat = lat
        self.lon = lon
        self.radius = radius
        self.creator = creator
        self.members = set()
        self.messages = []
        self.created = time.time()

    def join(self, peer_id):
        self.members.add(peer_id)

    def leave(self, peer_id):
        self.members.discard(peer_id)

    def send(self, peer_id, text):
        msg = {"sender": peer_id, "text": text, "ts": time.time()}
        self.messages.append(msg)
        return msg

    @property
    def count(self):
        return len(self.members)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  MeshRooms: location-based, 500m radius, ephemeral, join/send")


@boss(85, "MESH MAP VISUALIZATION", 3)
def boss85():
    p = BASE / "engine" / "beyond" / "meshmap.py"
    code = """\"\"\"\"Mesh Map — visualize peers, connections, transport types.\"\"\"
import math


class MeshNode:
    def __init__(self, peer_id, x=0, y=0, transport="tcp"):
        self.id = peer_id
        self.x = x
        self.y = y
        self.transport = transport
        self.connections = []
        self.pulse = 0.0


class MeshMapRenderer:
    TRANSPORT_COLORS = {
        "wifi": "#2ed573",
        "ble": "#7c5ce7",
        "tcp": "#ffa502",
        "relay": "#ff4757",
        "tor": "#555570",
    }

    def __init__(self):
        self.nodes = {}
        self.center_x = 400
        self.center_y = 300

    def add_node(self, peer_id, transport="tcp"):
        angle = len(self.nodes) * (2 * math.pi / max(len(self.nodes) + 1, 1))
        r = 150
        x = self.center_x + r * math.cos(angle)
        y = self.center_y + r * math.sin(angle)
        self.nodes[peer_id] = MeshNode(peer_id, x, y, transport)

    def add_connection(self, peer_a, peer_b, transport="tcp"):
        if peer_a in self.nodes:
            self.nodes[peer_a].connections.append((peer_b, transport))

    def render(self, draw, renderer, font_mgr):
        # Draw connections
        for nid, node in self.nodes.items():
            for conn_id, transport in node.connections:
                if conn_id in self.nodes:
                    other = self.nodes[conn_id]
                    color = self.TRANSPORT_COLORS.get(transport, "#888")
                    draw.line(renderer, int(node.x), int(node.y),
                             int(other.x), int(other.y), color)

        # Draw nodes
        for nid, node in self.nodes.items():
            color = self.TRANSPORT_COLORS.get(node.transport, "#888")
            draw.circle(renderer, int(node.x), int(node.y), 12, color)
            draw.text(renderer, font_mgr, nid[:4].hex() if isinstance(nid, bytes) else str(nid)[:4],
                     int(node.x)-12, int(node.y)+16, size=10, color="#f0f0f5")
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  MeshMap: nodes, connections, transport colors, circular layout")


@boss(86, "SNEAKERNET FILE SHARE", 2)
def boss86():
    p = BASE / "engine" / "beyond" / "sneakernet.py"
    code = """\"\"\"\"Sneakernet — export encrypted bundle to USB, import on other device.\"\"\"
import os, json, base64, time
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305


class SneakernetExporter:
    def __init__(self, key=None):
        self.key = key or ChaCha20Poly1305.generate_key()

    def export_messages(self, messages, output_path):
        payload = json.dumps(messages, default=str).encode()
        nonce = os.urandom(12)
        aead = ChaCha20Poly1305(self.key)
        ct = aead.encrypt(nonce, payload, None)

        bundle = {
            "version": 1,
            "ts": int(time.time()),
            "nonce": base64.b64encode(nonce).decode(),
            "data": base64.b64encode(ct).decode(),
            "count": len(messages),
        }
        with open(output_path, "w") as f:
            json.dump(bundle, f)
        return self.key


class SneakernetImporter:
    def __init__(self, key):
        self.key = key

    def import_bundle(self, input_path):
        with open(input_path) as f:
            bundle = json.load(f)
        nonce = base64.b64decode(bundle["nonce"])
        ct = base64.b64decode(bundle["data"])
        aead = ChaCha20Poly1305(self.key)
        payload = aead.decrypt(nonce, ct, None)
        return json.loads(payload)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Sneakernet: ChaCha20 encrypted export/import bundles")


@boss(87, "PEER TRUST Web of Trust", 2)
def boss87():
    p = BASE / "engine" / "beyond" / "trust.py"
    code = """\"\"\"\"Peer Trust — Web of Trust: verified, known, unknown.\"\"\"

class TrustLevel:
    UNKNOWN = 0
    KNOWN = 1
    VERIFIED = 2  # QR scan confirmed

class PeerTrust:
    def __init__(self):
        self._trust = {}
        self._vouches = {}

    def set_trust(self, peer_id, level):
        self._trust[peer_id] = level

    def get_trust(self, peer_id):
        return self._trust.get(peer_id, TrustLevel.UNKNOWN)

    def vouch(self, voucher, peer_id):
        if peer_id not in self._vouches:
            self._vouches[peer_id] = set()
        self._vouches[peer_id].add(voucher)

    def trust_chain(self, peer_id):
        vouchers = self._vouches.get(peer_id, set())
        verified = [v for v in vouchers if self.get_trust(v) == TrustLevel.VERIFIED]
        return {"vouchers": list(vouchers), "verified_vouchers": verified,
                "trust": self.get_trust(peer_id)}

    def trust_label(self, peer_id):
        level = self.get_trust(peer_id)
        return {TrustLevel.UNKNOWN: "Unknown", TrustLevel.KNOWN: "Known",
                TrustLevel.VERIFIED: "✅ Verified"}[level]
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Trust: Web of Trust, vouch chain, unknown/known/verified")


@boss(88, "RELAY GAMIFICATION", 1)
def boss88():
    p = BASE / "engine" / "beyond" / "gamification.py"
    code = """\"\"\"\"Relay Gamification — earn ranks by relaying mesh messages.\"\"\"

RANKS = [
    (0, "Rookie", "🌱"),
    (10, "Helper", "🤝"),
    (50, "Relay Pro", "📡"),
    (100, "Mesh Hero", "🦸"),
    (500, "Network Legend", "🏆"),
    (1000, "Mesh God", "⚡"),
]


class RelayScore:
    def __init__(self, peer_id):
        self.peer_id = peer_id
        self.relayed = 0

    def add(self, count=1):
        self.relayed += count

    @property
    def rank(self):
        for threshold, name, icon in reversed(RANKS):
            if self.relayed >= threshold:
                return f"{icon} {name}"
        return "🌱 Rookie"

    @property
    def next_rank_progress(self):
        for threshold, name, icon in RANKS:
            if self.relayed < threshold:
                prev = 0
                for t2, _, _ in RANKS:
                    if t2 < threshold:
                        prev = t2
                return (self.relayed - prev) / max(threshold - prev, 1)
        return 1.0
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Gamification: 6 ranks (Rookie→Mesh God), progress tracking")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE XIII — BEYOND REALM")
    print("=" * 60)
    for fn in [boss81,boss82,boss83,boss84,boss85,boss86,boss87,boss88]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE XIII COMPLETE: {d}/8 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE XIV — POLISH ARENA (Bosses 89-95)")
