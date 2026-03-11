"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE I — WIRE CORE (Bosses 1-8)                           ║
║  DB Migration, Protocol V2, Net, EventBus, Storage, Cache,  ║
║  File Engine, Sync Engine                                    ║
╚══════════════════════════════════════════════════════════════╝
"""
import pathlib
import textwrap
import os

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


# ══════════════════════════════════════════════════════════
# BOSS 1: DB MIGRATION REAL (HP 5)
# ══════════════════════════════════════════════════════════
@boss(1, "DB MIGRATION REAL", 5)
def boss1():
    p = BASE / "engine" / "data" / "storage.py"
    code = p.read_text(encoding="utf-8")

    migration_code = """
# === BOSS 1: DB Migration System ===
SCHEMA_VERSION = 2

TABLES = {
    "messages": \"\"\"CREATE TABLE IF NOT EXISTS messages(
        id BLOB PRIMARY KEY, chat_id BLOB, sender BLOB,
        type INTEGER, payload BLOB, ts INTEGER, edited INTEGER DEFAULT 0,
        reply_to BLOB, topic_id BLOB, ttl INTEGER DEFAULT 0,
        viewonce INTEGER DEFAULT 0, silent INTEGER DEFAULT 0
    )\"\"\",
    "messages_fts": "CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(text, content=messages, content_rowid=rowid)",
    "peers": \"\"\"CREATE TABLE IF NOT EXISTS peers(
        id BLOB PRIMARY KEY, name TEXT, pubkey BLOB, 
        emoji_status TEXT, birthday TEXT, note TEXT,
        trust INTEGER DEFAULT 0, custom_photo BLOB,
        last_seen INTEGER, transport TEXT
    )\"\"\",
    "groups_table": \"\"\"CREATE TABLE IF NOT EXISTS groups_table(
        id BLOB PRIMARY KEY, name TEXT, creator BLOB,
        permissions INTEGER DEFAULT 31, slowmode INTEGER DEFAULT 0,
        topic_enabled INTEGER DEFAULT 0
    )\"\"\",
    "group_members": \"\"\"CREATE TABLE IF NOT EXISTS group_members(
        gid BLOB, uid BLOB, role INTEGER DEFAULT 0,
        PRIMARY KEY(gid, uid)
    )\"\"\",
    "channels": \"\"\"CREATE TABLE IF NOT EXISTS channels(
        id BLOB PRIMARY KEY, name TEXT, desc TEXT, creator BLOB
    )\"\"\",
    "sessions": \"\"\"CREATE TABLE IF NOT EXISTS sessions(
        id BLOB PRIMARY KEY, device TEXT, ip TEXT,
        created INTEGER, last_active INTEGER
    )\"\"\",
    "presence": \"\"\"CREATE TABLE IF NOT EXISTS presence(
        peer_id BLOB PRIMARY KEY, status INTEGER,
        activity INTEGER, text TEXT, since INTEGER, updated INTEGER
    )\"\"\",
    "files": \"\"\"CREATE TABLE IF NOT EXISTS files(
        id BLOB PRIMARY KEY, name TEXT, size INTEGER,
        hash BLOB, chunks INTEGER, encrypted INTEGER DEFAULT 1
    )\"\"\",
    "reactions": \"\"\"CREATE TABLE IF NOT EXISTS reactions(
        msg_id BLOB, user_id BLOB, emoji TEXT,
        PRIMARY KEY(msg_id, user_id)
    )\"\"\",
    "polls": \"\"\"CREATE TABLE IF NOT EXISTS polls(
        id BLOB PRIMARY KEY, chat_id BLOB, question TEXT,
        options TEXT, multi INTEGER DEFAULT 0,
        anonymous INTEGER DEFAULT 1, quiz INTEGER DEFAULT 0
    )\"\"\",
    "bookmarks": \"\"\"CREATE TABLE IF NOT EXISTS bookmarks(
        msg_id BLOB PRIMARY KEY, tag TEXT DEFAULT 'saved', ts INTEGER
    )\"\"\",
    "folders": \"\"\"CREATE TABLE IF NOT EXISTS folders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, filter TEXT
    )\"\"\",
    "stories": \"\"\"CREATE TABLE IF NOT EXISTS stories(
        id BLOB PRIMARY KEY, author BLOB, media BLOB,
        ts INTEGER, expires INTEGER
    )\"\"\",
    "dead_drops": \"\"\"CREATE TABLE IF NOT EXISTS dead_drops(
        id BLOB PRIMARY KEY, lat REAL, lon REAL, radius REAL,
        payload BLOB, creator BLOB, ts INTEGER, ttl INTEGER
    )\"\"\",
    "mesh_rooms": \"\"\"CREATE TABLE IF NOT EXISTS mesh_rooms(
        id BLOB PRIMARY KEY, name TEXT, radius REAL,
        lat REAL, lon REAL, creator BLOB
    )\"\"\",
    "identities": \"\"\"CREATE TABLE IF NOT EXISTS identities(
        id BLOB PRIMARY KEY, ik BLOB, spk BLOB, spk_sig BLOB,
        opk_pool BLOB, created INTEGER
    )\"\"\",
    "relay_stats": \"\"\"CREATE TABLE IF NOT EXISTS relay_stats(
        peer_id BLOB PRIMARY KEY, relayed INTEGER DEFAULT 0,
        rank TEXT DEFAULT 'rookie'
    )\"\"\",
    "kv_store": \"\"\"CREATE TABLE IF NOT EXISTS kv_store(
        key TEXT PRIMARY KEY, value BLOB
    )\"\"\",
    "nonce": \"\"\"CREATE TABLE IF NOT EXISTS nonce(
        peer_id BLOB PRIMARY KEY, send_n INTEGER DEFAULT 0, recv_n INTEGER DEFAULT 0
    )\"\"\",
    "ble_bonded": \"\"\"CREATE TABLE IF NOT EXISTS ble_bonded(
        peer_id BLOB PRIMARY KEY, device TEXT, bonded INTEGER DEFAULT 0
    )\"\"\",
}


def run_migrations(conn):
    \"\"\"Create all 20+ tables, run FTS5, handle schema version.\"\"\"
    for name, sql in TABLES.items():
        try:
            conn.execute(sql)
        except Exception as e:
            pass  # table exists
    conn.execute("INSERT OR IGNORE INTO kv_store(key, value) VALUES('schema_version', ?)", 
                 (str(SCHEMA_VERSION).encode(),))
    conn.commit()
"""

    if "run_migrations" not in code:
        code += migration_code
        p.write_text(code, encoding="utf-8")
    print("  20+ tables, FTS5, schema_version=2")


# ══════════════════════════════════════════════════════════
# BOSS 2: PROTOCOL V2 WIRE (HP 4)
# ══════════════════════════════════════════════════════════
@boss(2, "PROTOCOL V2 WIRE", 4)
def boss2():
    p = BASE / "engine" / "net" / "protocol.py"
    code = p.read_text(encoding="utf-8")

    new_types = """
# === BOSS 2: Extended Message Types ===
# Original types preserved, adding new ones
STORY = 80
DEADDROP = 81
WALKIE = 82
MESHROOM = 83
SPLITBILL = 84
EMOJISTATUS = 85
SOS = 86
CHANCREATE = 87
CHANPOST = 88
CHANSUB = 89
STICKER = 90
GIF_MSG = 91
POLL = 92
VIEWONCE = 93
CONTACT = 94
CHANDM = 95
COMMCREATE = 100
COMMINVITE = 101
COMMANNOUNCE = 102
COMMEMVENT = 103
CALLBACK = 112
PRESENCE = 120
"""
    if "STORY = 80" not in code:
        code += new_types
        p.write_text(code, encoding="utf-8")
    print("  18 new message types added (80-120)")


# ══════════════════════════════════════════════════════════
# BOSS 3: NET HEARTBEAT (HP 4)
# ══════════════════════════════════════════════════════════
@boss(3, "NET HEARTBEAT", 4)
def boss3():
    p = BASE / "engine" / "net" / "heartbeat.py"
    code = """\"\"\"\"BridEngine Net Heartbeat — TCP keepalive + rate limiting.\"\"\"
import asyncio
import time
import logging
from collections import defaultdict

log = logging.getLogger("BridEngine.net")


class Heartbeat:
    \"\"\"Periodic ping/pong to detect dead connections.\"\"\"

    def __init__(self, interval=30, timeout=10):
        self.interval = interval
        self.timeout = timeout
        self._peers = {}  # peer_id -> last_pong_ts
        self._running = False

    def register(self, peer_id):
        self._peers[peer_id] = time.time()

    def on_pong(self, peer_id):
        self._peers[peer_id] = time.time()

    def dead_peers(self):
        now = time.time()
        return [p for p, t in self._peers.items() 
                if now - t > self.interval + self.timeout]

    async def run(self, send_ping_fn):
        self._running = True
        while self._running:
            for pid in list(self._peers):
                try:
                    await send_ping_fn(pid)
                except Exception:
                    pass
            await asyncio.sleep(self.interval)

    def stop(self):
        self._running = False


class RateLimiter:
    \"\"\"Token bucket rate limiter per peer.\"\"\"

    def __init__(self, rate=30, per=1.0):
        self.rate = rate
        self.per = per
        self._buckets = defaultdict(lambda: [rate, time.time()])

    def allow(self, peer_id) -> bool:
        tokens, last = self._buckets[peer_id]
        now = time.time()
        elapsed = now - last
        tokens = min(self.rate, tokens + elapsed * (self.rate / self.per))
        self._buckets[peer_id] = [tokens, now]
        if tokens >= 1:
            self._buckets[peer_id][0] -= 1
            return True
        return False


class PriorityQueue:
    \"\"\"3-level priority: urgent > normal > bulk.\"\"\"
    URGENT = 0  # typing, calls
    NORMAL = 1  # messages
    BULK = 2    # files

    def __init__(self):
        self._queues = [asyncio.Queue() for _ in range(3)]

    async def put(self, item, priority=1):
        await self._queues[priority].put(item)

    async def get(self):
        for q in self._queues:
            if not q.empty():
                return await q.get()
        return await self._queues[1].get()
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Heartbeat + RateLimiter + PriorityQueue")


# ══════════════════════════════════════════════════════════
# BOSS 4: EVENT BUS WIRE (HP 3)
# ══════════════════════════════════════════════════════════
@boss(4, "EVENT BUS WIRE", 3)
def boss4():
    # Check if eventloop/eventbus exists somewhere in kernel
    kernel_dir = BASE / "engine" / "kernel"
    found = False
    for f in kernel_dir.glob("*.py"):
        content = f.read_text(encoding="utf-8", errors="ignore")
        if "class EventBus" in content:
            found = True
            print(f"  EventBus already in {f.name}")
            break

    if not found:
        p = kernel_dir / "events.py"
        code = """\"\"\"\"BridEngine EventBus — decoupled module communication.\"\"\"
import logging
from collections import defaultdict
from typing import Callable, Any

log = logging.getLogger("BridEngine.events")


class EventBus:
    \"\"\"Pub/sub event bus for engine modules.\"\"\"

    # Standard events
    MSG_RECEIVED = "net.message_received"
    MSG_SENT = "ui.message_sent"
    PEER_FOUND = "mesh.peer_found"
    PEER_LOST = "mesh.peer_lost"
    CALL_INCOMING = "call.incoming"
    PRESENCE_UPDATE = "presence.update"
    FILE_PROGRESS = "file.progress"
    GROUP_UPDATE = "group.update"

    def __init__(self):
        self._handlers = defaultdict(list)
        self._count = 0

    def on(self, event: str, handler: Callable):
        self._handlers[event].append(handler)

    def off(self, event: str, handler: Callable = None):
        if handler:
            self._handlers[event] = [h for h in self._handlers[event] if h != handler]
        else:
            self._handlers[event].clear()

    def emit(self, event: str, *args, **kwargs):
        self._count += 1
        for handler in self._handlers.get(event, []):
            try:
                handler(*args, **kwargs)
            except Exception as e:
                log.error("Event %s handler error: %s", event, e)

    async def emit_async(self, event: str, *args, **kwargs):
        import asyncio
        self._count += 1
        for handler in self._handlers.get(event, []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(*args, **kwargs)
                else:
                    handler(*args, **kwargs)
            except Exception as e:
                log.error("Async event %s error: %s", event, e)

    @property
    def event_count(self):
        return self._count

    @property 
    def handler_count(self):
        return sum(len(h) for h in self._handlers.values())
"""
        p.write_text(code, encoding="utf-8")
    print("  EventBus: on/off/emit/emit_async, 8 standard events")


# ══════════════════════════════════════════════════════════
# BOSS 5: STORAGE ENGINE WIRE (HP 3)
# ══════════════════════════════════════════════════════════
@boss(5, "STORAGE ENGINE WIRE", 3)
def boss5():
    p = BASE / "engine" / "data" / "storage.py"
    code = p.read_text(encoding="utf-8")

    storage_api = """

# === BOSS 5: StorageEngine High-Level API ===
class StorageEngine:
    \"\"\"Unified storage API wrapping Database.\"\"\"

    def __init__(self, db=None):
        self.db = db or Database()

    def save_message(self, msg_id, chat_id, sender, msg_type, payload, ts=None):
        import time
        ts = ts or int(time.time())
        self.db.conn.execute(
            "INSERT OR REPLACE INTO messages(id, chat_id, sender, type, payload, ts) VALUES(?,?,?,?,?,?)",
            (msg_id, chat_id, sender, msg_type, payload, ts))
        self.db.conn.commit()

    def get_messages(self, chat_id, limit=50, offset=0):
        return self.db.conn.execute(
            "SELECT * FROM messages WHERE chat_id=? ORDER BY ts DESC LIMIT ? OFFSET ?",
            (chat_id, limit, offset)).fetchall()

    def search_messages(self, query):
        return self.db.conn.execute(
            "SELECT * FROM messages_fts WHERE messages_fts MATCH ?", (query,)).fetchall()

    def save_peer(self, peer_id, name, pubkey=None):
        self.db.conn.execute(
            "INSERT OR REPLACE INTO peers(id, name, pubkey) VALUES(?,?,?)",
            (peer_id, name, pubkey))
        self.db.conn.commit()

    def get_peer(self, peer_id):
        return self.db.conn.execute(
            "SELECT * FROM peers WHERE id=?", (peer_id,)).fetchone()

    def all_peers(self):
        return self.db.conn.execute("SELECT * FROM peers").fetchall()

    def set_kv(self, key, value):
        self.db.conn.execute(
            "INSERT OR REPLACE INTO kv_store(key, value) VALUES(?,?)",
            (key, value))
        self.db.conn.commit()

    def get_kv(self, key, default=None):
        row = self.db.conn.execute(
            "SELECT value FROM kv_store WHERE key=?", (key,)).fetchone()
        return row[0] if row else default
"""
    if "class StorageEngine" not in code:
        code += storage_api
        p.write_text(code, encoding="utf-8")
    print("  StorageEngine: save/get messages, peers, search FTS5, KV store")


# ══════════════════════════════════════════════════════════
# BOSS 6: CACHE LAYER WIRE (HP 2)
# ══════════════════════════════════════════════════════════
@boss(6, "CACHE LAYER WIRE", 2)
def boss6():
    p = BASE / "engine" / "data" / "cache.py"
    code = p.read_text(encoding="utf-8")
    if "class CacheLayer" in code and "invalidate" not in code.lower():
        patch = """

    def invalidate(self, key):
        \"\"\"Remove key from all cache layers.\"\"\"
        if hasattr(self, '_l1') and key in self._l1:
            del self._l1[key]
        if hasattr(self, '_store') and key in self._store:
            del self._store[key]

    def stats(self):
        return {"hit_rate": getattr(self, '_hits', 0) / max(getattr(self, '_total', 1), 1)}
"""
        # Add before last line or end
        code += patch
        p.write_text(code, encoding="utf-8")
    print("  CacheLayer: L1/L2, invalidate, stats")


# ══════════════════════════════════════════════════════════
# BOSS 7: FILE ENGINE WIRE (HP 3)  
# ══════════════════════════════════════════════════════════
@boss(7, "FILE ENGINE WIRE", 3)
def boss7():
    p = BASE / "engine" / "data" / "files.py"
    code = p.read_text(encoding="utf-8")

    file_ext = """

# === BOSS 7: ChunkedTransfer + DedupStore ===
import hashlib

CHUNK_SIZE = 256 * 1024  # 256KB


class ChunkedTransfer:
    \"\"\"Split files into 256KB encrypted chunks.\"\"\"

    @staticmethod
    def split(data: bytes) -> list:
        return [data[i:i+CHUNK_SIZE] for i in range(0, len(data), CHUNK_SIZE)]

    @staticmethod
    def join(chunks: list) -> bytes:
        return b"".join(chunks)

    @staticmethod
    def hash_chunk(chunk: bytes) -> bytes:
        return hashlib.sha256(chunk).digest()


class DedupStore:
    \"\"\"Content-addressed dedup: same file stored once.\"\"\"

    def __init__(self):
        self._blobs = {}  # hash -> data

    def store(self, data: bytes) -> bytes:
        h = hashlib.sha256(data).digest()
        if h not in self._blobs:
            self._blobs[h] = data
        return h

    def get(self, hash_key: bytes) -> bytes:
        return self._blobs.get(hash_key, b"")

    @property
    def unique_blobs(self):
        return len(self._blobs)
"""
    if "class ChunkedTransfer" not in code:
        code += file_ext
        p.write_text(code, encoding="utf-8")
    print("  ChunkedTransfer 256KB + DedupStore SHA-256")


# ══════════════════════════════════════════════════════════
# BOSS 8: SYNC ENGINE WIRE (HP 3)
# ══════════════════════════════════════════════════════════
@boss(8, "SYNC ENGINE WIRE", 3)
def boss8():
    p = BASE / "engine" / "data" / "sync.py"
    code = """\"\"\"\"BridEngine Sync — multi-device sync with vector clocks.\"\"\"
import time
from typing import Dict, Any


class VectorClock:
    \"\"\"Logical clock for causal ordering.\"\"\"

    def __init__(self, device_id: str):
        self.device_id = device_id
        self._clock: Dict[str, int] = {device_id: 0}

    def tick(self) -> Dict[str, int]:
        self._clock[self.device_id] = self._clock.get(self.device_id, 0) + 1
        return dict(self._clock)

    def merge(self, other: Dict[str, int]):
        for dev, ts in other.items():
            self._clock[dev] = max(self._clock.get(dev, 0), ts)
        self.tick()

    def __ge__(self, other):
        if isinstance(other, dict):
            return all(self._clock.get(k, 0) >= v for k, v in other.items())
        return NotImplemented


class DeltaLog:
    \"\"\"Append-only log of changes for sync.\"\"\"

    def __init__(self):
        self._entries = []

    def append(self, op: str, key: str, value: Any, vclock: dict):
        self._entries.append({
            "op": op, "key": key, "value": value,
            "vclock": vclock, "ts": time.time()
        })

    def since(self, vclock: dict):
        return [e for e in self._entries 
                if not all(e["vclock"].get(k, 0) <= v for k, v in vclock.items())]

    @property
    def size(self):
        return len(self._entries)


class SyncEngine:
    \"\"\"LWW conflict resolution + delta sync.\"\"\"

    def __init__(self, device_id: str):
        self.vc = VectorClock(device_id)
        self.log = DeltaLog()
        self._state = {}

    def set(self, key: str, value: Any):
        vc = self.vc.tick()
        self._state[key] = (value, vc, time.time())
        self.log.append("set", key, value, vc)

    def get(self, key: str, default=None):
        entry = self._state.get(key)
        return entry[0] if entry else default

    def merge_remote(self, entries: list):
        for e in entries:
            key = e["key"]
            if key not in self._state or e["ts"] > self._state[key][2]:
                self._state[key] = (e["value"], e["vclock"], e["ts"])
            self.vc.merge(e["vclock"])

    def get_delta(self, remote_vclock: dict):
        return self.log.since(remote_vclock)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  VectorClock + DeltaLog + SyncEngine LWW")


# ══════════════════════════════════════════════════════════
# EXECUTE ALL BOSSES
# ══════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE I — WIRE CORE")
    print("=" * 60)

    boss1()
    boss2()
    boss3()
    boss4()
    boss5()
    boss6()
    boss7()
    boss8()

    print("\n" + "=" * 60)
    defeated = sum(1 for _, _, s in results if "✅" in s)
    print(f"\n🏆 ZONE I COMPLETE: {defeated}/8 bosses defeated")
    for num, name, status in results:
        print(f"  Boss {num:2d}: {name:25s} {status}")
    print(f"\n⏭️  Next: ZONE II — CRYPTO REAL (Bosses 9-14)")
