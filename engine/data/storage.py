"""BOSS 21: STORAGE ENGINE — SQLite WAL + FTS5 + Migrations + KV.

Wraps existing db.py (BridNet production DB) and adds engine-level
features: migration runner, KV store, unified search, browser tables.
"""
import sqlite3, os, json, time, logging, threading
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
log = logging.getLogger("data.storage")

SCHEMA_VERSION = 4

MIGRATIONS: List[str] = [
    # v1: core messenger tables
    """
    CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY, chat_id TEXT NOT NULL, sender_id TEXT NOT NULL,
        type TEXT DEFAULT 'text', body BLOB, metadata TEXT,
        timestamp REAL NOT NULL, delivered INTEGER DEFAULT 0,
        read INTEGER DEFAULT 0, edited INTEGER DEFAULT 0, deleted INTEGER DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_msg_chat ON messages(chat_id, timestamp);
    CREATE INDEX IF NOT EXISTS idx_msg_sender ON messages(sender_id);
    CREATE TABLE IF NOT EXISTS peers (
        peer_id TEXT PRIMARY KEY, display_name TEXT, ik_pub BLOB,
        ik_sign_pub BLOB, last_seen REAL, status TEXT DEFAULT 'offline',
        transport TEXT DEFAULT 'wifi', address TEXT DEFAULT '', metadata TEXT
    );
    CREATE TABLE IF NOT EXISTS sessions (
        session_id TEXT PRIMARY KEY, peer_id TEXT NOT NULL,
        ratchet_state BLOB, created_at REAL, updated_at REAL,
        FOREIGN KEY(peer_id) REFERENCES peers(peer_id)
    );
    CREATE TABLE IF NOT EXISTS crypto_keys (
        key_id TEXT PRIMARY KEY, key_type TEXT NOT NULL,
        public_key BLOB, private_key_enc BLOB,
        created_at REAL, expires_at REAL
    );
    CREATE TABLE IF NOT EXISTS chats (
        id TEXT PRIMARY KEY, chat_type TEXT DEFAULT 'private',
        title TEXT DEFAULT '', peer_id TEXT DEFAULT '',
        created_at REAL, last_message_id TEXT DEFAULT '',
        last_message_text TEXT DEFAULT '', last_message_time REAL DEFAULT 0,
        unread_count INTEGER DEFAULT 0, is_pinned INTEGER DEFAULT 0,
        is_muted INTEGER DEFAULT 0, is_archived INTEGER DEFAULT 0,
        draft TEXT DEFAULT '', metadata TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT NOT NULL,
        updated_at REAL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS identity (
        key TEXT PRIMARY KEY, value BLOB NOT NULL,
        created_at REAL DEFAULT 0
    );
    """,
    # v2: groups + channels
    """
    CREATE TABLE IF NOT EXISTS groups (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT DEFAULT '',
        owner_id TEXT NOT NULL, avatar_path TEXT DEFAULT '',
        created_at REAL, max_members INTEGER DEFAULT 1000,
        is_public INTEGER DEFAULT 0, invite_link TEXT DEFAULT '',
        epoch INTEGER DEFAULT 0, metadata TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS group_members (
        group_id TEXT NOT NULL, user_id TEXT NOT NULL,
        role TEXT DEFAULT 'member', joined_at REAL,
        is_muted INTEGER DEFAULT 0, muted_until REAL DEFAULT 0,
        PRIMARY KEY(group_id, user_id)
    );
    CREATE TABLE IF NOT EXISTS channels (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT DEFAULT '',
        owner_id TEXT NOT NULL, avatar_path TEXT DEFAULT '',
        created_at REAL, subscriber_count INTEGER DEFAULT 0,
        is_public INTEGER DEFAULT 1, invite_link TEXT DEFAULT '', metadata TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS channel_subscribers (
        channel_id TEXT NOT NULL, user_id TEXT NOT NULL,
        joined_at REAL, PRIMARY KEY(channel_id, user_id)
    );
    """,
    # v3: browser + files + reactions + polls + presence
    """
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL,
        title TEXT, visited_at REAL, visit_count INTEGER DEFAULT 1
    );
    CREATE INDEX IF NOT EXISTS idx_hist_url ON history(url);
    CREATE TABLE IF NOT EXISTS bookmarks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL,
        title TEXT, folder TEXT DEFAULT 'root', created_at REAL
    );
    CREATE TABLE IF NOT EXISTS cookies (
        domain TEXT, name TEXT, value TEXT, path TEXT DEFAULT '/',
        expires REAL, secure INTEGER DEFAULT 0, httponly INTEGER DEFAULT 0,
        PRIMARY KEY(domain, name, path)
    );
    CREATE TABLE IF NOT EXISTS downloads (
        id TEXT PRIMARY KEY, url TEXT, filename TEXT, size INTEGER,
        downloaded INTEGER DEFAULT 0, status TEXT DEFAULT 'pending',
        created_at REAL, completed_at REAL
    );
    CREATE TABLE IF NOT EXISTS files (
        id TEXT PRIMARY KEY, message_id TEXT, chat_id TEXT,
        filename TEXT NOT NULL, filepath TEXT NOT NULL,
        filesize INTEGER DEFAULT 0, mimetype TEXT DEFAULT '',
        sha256 TEXT DEFAULT '', uploaded_at REAL, is_view_once INTEGER DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_files_chat ON files(chat_id);
    CREATE TABLE IF NOT EXISTS reactions (
        message_id TEXT NOT NULL, user_id TEXT NOT NULL, emoji TEXT NOT NULL,
        created_at REAL, PRIMARY KEY(message_id, user_id, emoji)
    );
    CREATE TABLE IF NOT EXISTS polls (
        id TEXT PRIMARY KEY, message_id TEXT, chat_id TEXT,
        question TEXT NOT NULL, options TEXT NOT NULL,
        poll_type TEXT DEFAULT 'regular', is_anonymous INTEGER DEFAULT 1,
        allows_multi INTEGER DEFAULT 0, close_at REAL DEFAULT 0, created_at REAL
    );
    CREATE TABLE IF NOT EXISTS poll_votes (
        poll_id TEXT NOT NULL, user_id TEXT NOT NULL, option_idx INTEGER NOT NULL,
        voted_at REAL, PRIMARY KEY(poll_id, user_id, option_idx)
    );
    CREATE TABLE IF NOT EXISTS presence (
        user_id TEXT PRIMARY KEY, status TEXT DEFAULT 'offline',
        last_active REAL DEFAULT 0, activity_type TEXT DEFAULT '',
        activity_name TEXT DEFAULT '', custom_status TEXT DEFAULT '',
        custom_emoji TEXT DEFAULT ''
    );
    """,
    # v4: FTS5 full-text search
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
        body, chat_id, sender_id, content=messages, content_rowid=rowid
    );
    CREATE TABLE IF NOT EXISTS kv_store (
        key TEXT PRIMARY KEY, value BLOB, updated_at REAL
    );
    """,
]


class Migration:
    """Schema migration runner — auto applies DDL per version."""
    def __init__(self, db: sqlite3.Connection):
        self._db = db

    def current_version(self) -> int:
        try:
            self._db.execute("CREATE TABLE IF NOT EXISTS _schema_version (version INTEGER)")
            row = self._db.execute("SELECT MAX(version) FROM _schema_version").fetchone()
            return row[0] or 0 if row else 0
        except:
            return 0

    def migrate(self, target: int = SCHEMA_VERSION) -> int:
        cur = self.current_version()
        if cur >= target:
            return cur
        for v in range(cur, target):
            log.info(f"Migration v{v} → v{v+1}")
            for stmt in MIGRATIONS[v].strip().split(";"):
                stmt = stmt.strip()
                if stmt:
                    try:
                        self._db.execute(stmt)
                    except sqlite3.OperationalError as e:
                        if "already exists" not in str(e):
                            log.warning(f"Migration stmt warning: {e}")
            self._db.execute("INSERT INTO _schema_version (version) VALUES (?)", (v + 1,))
        self._db.commit()
        log.info(f"Migrated to v{target}")
        return target


class Database:
    """Thread-safe SQLite wrapper: WAL mode, mmap, 8MB cache."""
    def __init__(self, path: str = ":memory:"):
        self.path = path
        self._local = threading.local()

    @property
    def conn(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.path, timeout=10)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA foreign_keys=ON")
            self._local.conn.execute("PRAGMA synchronous=NORMAL")
            self._local.conn.execute("PRAGMA cache_size=-8000")
            self._local.conn.execute("PRAGMA temp_store=MEMORY")
            self._local.conn.execute("PRAGMA mmap_size=268435456")
        return self._local.conn

    def open(self) -> "Database":
        Migration(self.conn).migrate()
        log.info(f"DB opened: {self.path} (v{SCHEMA_VERSION})")
        return self

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None

    def execute(self, sql, params=()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def executemany(self, sql, seq) -> sqlite3.Cursor:
        return self.conn.executemany(sql, seq)

    def fetchone(self, sql, params=()) -> Optional[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchone()

    def fetchall(self, sql, params=()) -> List[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def commit(self):
        self.conn.commit()

    def __enter__(self): return self.open()
    def __exit__(self, *a): self.close()


class KVStore:
    """Key-value store on SQLite — settings, identity, config."""
    def __init__(self, db: Database, table: str = "kv_store"):
        self._db = db
        self._table = table
        db.execute(f"CREATE TABLE IF NOT EXISTS {table} (key TEXT PRIMARY KEY, value BLOB, updated_at REAL)")
        db.commit()

    def get(self, key: str, default=None):
        row = self._db.fetchone(f"SELECT value FROM {self._table} WHERE key=?", (key,))
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except:
            return row["value"]

    def set(self, key: str, value):
        v = json.dumps(value).encode() if not isinstance(value, (bytes, bytearray)) else value
        self._db.execute(
            f"INSERT OR REPLACE INTO {self._table} (key,value,updated_at) VALUES (?,?,?)",
            (key, v, time.time()))
        self._db.commit()

    def delete(self, key: str):
        self._db.execute(f"DELETE FROM {self._table} WHERE key=?", (key,))
        self._db.commit()

    def keys(self) -> List[str]:
        return [r["key"] for r in self._db.fetchall(f"SELECT key FROM {self._table}")]

    def __contains__(self, key):
        return self.get(key) is not None

    def __len__(self):
        return self._db.fetchone(f"SELECT COUNT(*) as c FROM {self._table}")["c"]


class StorageEngine:
    """Unified storage: DB + KV + FTS search + message/peer/chat CRUD.

    Compatible with existing db.py dataclasses — just pass raw dicts.
    """
    def __init__(self, data_dir: str = ".", db_name: str = "bridengine.db"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db = Database(str(self.data_dir / db_name))
        self.kv: Optional[KVStore] = None

    def open(self) -> "StorageEngine":
        self.db.open()
        self.kv = KVStore(self.db)
        return self

    def close(self):
        self.db.close()

    # ── messages ──
    def save_message(self, msg_id, chat_id, sender_id, body,
                     msg_type="text", metadata=None, timestamp=None):
        ts = timestamp or time.time()
        b = body if isinstance(body, bytes) else (body.encode() if isinstance(body, str) else b"")
        self.db.execute(
            "INSERT OR REPLACE INTO messages (id,chat_id,sender_id,type,body,metadata,timestamp) "
            "VALUES (?,?,?,?,?,?,?)",
            (msg_id, chat_id, sender_id, msg_type, b,
             json.dumps(metadata) if metadata else None, ts))
        # FTS index
        txt = body if isinstance(body, str) else body.decode("utf-8", errors="replace") if isinstance(body, bytes) else ""
        if txt:
            try:
                self.db.execute(
                    "INSERT INTO messages_fts (rowid,body,chat_id,sender_id) "
                    "VALUES (last_insert_rowid(),?,?,?)", (txt, chat_id, sender_id))
            except:
                pass
        self.db.commit()
        return ts

    def get_messages(self, chat_id, limit=50, before=None) -> List:
        if before:
            return self.db.fetchall(
                "SELECT * FROM messages WHERE chat_id=? AND timestamp<? ORDER BY timestamp DESC LIMIT ?",
                (chat_id, before, limit))
        return self.db.fetchall(
            "SELECT * FROM messages WHERE chat_id=? ORDER BY timestamp DESC LIMIT ?",
            (chat_id, limit))

    def search_messages(self, query, chat_id=None, limit=50) -> List:
        if chat_id:
            return self.db.fetchall(
                "SELECT m.* FROM messages m JOIN messages_fts f ON m.rowid=f.rowid "
                "WHERE messages_fts MATCH ? AND m.chat_id=? ORDER BY m.timestamp DESC LIMIT ?",
                (query, chat_id, limit))
        return self.db.fetchall(
            "SELECT m.* FROM messages m JOIN messages_fts f ON m.rowid=f.rowid "
            "WHERE messages_fts MATCH ? ORDER BY m.timestamp DESC LIMIT ?",
            (query, limit))

    def delete_message(self, msg_id):
        self.db.execute("DELETE FROM messages WHERE id=?", (msg_id,))
        self.db.commit()

    # ── peers ──
    def save_peer(self, peer_id, name=None, ik_pub=None, ik_sign_pub=None,
                  transport="wifi", address=""):
        self.db.execute(
            "INSERT OR REPLACE INTO peers "
            "(peer_id,display_name,ik_pub,ik_sign_pub,last_seen,transport,address) "
            "VALUES (?,?,?,?,?,?,?)",
            (peer_id, name, ik_pub, ik_sign_pub, time.time(), transport, address))
        self.db.commit()

    def get_peer(self, peer_id) -> Optional[sqlite3.Row]:
        return self.db.fetchone("SELECT * FROM peers WHERE peer_id=?", (peer_id,))

    def all_peers(self) -> List:
        return self.db.fetchall("SELECT * FROM peers ORDER BY last_seen DESC")

    # ── chats ──
    def save_chat(self, chat_id, chat_type="private", title="", peer_id=""):
        self.db.execute(
            "INSERT OR REPLACE INTO chats (id,chat_type,title,peer_id,created_at) VALUES (?,?,?,?,?)",
            (chat_id, chat_type, title, peer_id, time.time()))
        self.db.commit()

    def get_chats(self, include_archived=False) -> List:
        if include_archived:
            return self.db.fetchall("SELECT * FROM chats ORDER BY is_pinned DESC, last_message_time DESC")
        return self.db.fetchall(
            "SELECT * FROM chats WHERE is_archived=0 ORDER BY is_pinned DESC, last_message_time DESC")

    def get_chat(self, chat_id) -> Optional[sqlite3.Row]:
        return self.db.fetchone("SELECT * FROM chats WHERE id=?", (chat_id,))

    # ── groups ──
    def save_group(self, group_id, title, owner_id, **kw):
        self.db.execute(
            "INSERT OR REPLACE INTO groups (id,title,owner_id,created_at) VALUES (?,?,?,?)",
            (group_id, title, owner_id, time.time()))
        self.db.commit()

    def get_group(self, group_id):
        return self.db.fetchone("SELECT * FROM groups WHERE id=?", (group_id,))

    # ── browser history ──
    def add_history(self, url, title=None):
        existing = self.db.fetchone("SELECT id, visit_count FROM history WHERE url=?", (url,))
        if existing:
            self.db.execute(
                "UPDATE history SET visit_count=?, visited_at=?, title=COALESCE(?,title) WHERE id=?",
                (existing["visit_count"] + 1, time.time(), title, existing["id"]))
        else:
            self.db.execute("INSERT INTO history (url,title,visited_at) VALUES (?,?,?)",
                            (url, title, time.time()))
        self.db.commit()

    def search_history(self, query, limit=20) -> List:
        return self.db.fetchall(
            "SELECT * FROM history WHERE url LIKE ? OR title LIKE ? ORDER BY visited_at DESC LIMIT ?",
            (f"%{query}%", f"%{query}%", limit))

    # ── presence ──
    def update_presence(self, user_id, status="online"):
        self.db.execute(
            "INSERT OR REPLACE INTO presence (user_id,status,last_active) VALUES (?,?,?)",
            (user_id, status, time.time()))
        self.db.commit()

    def get_presence(self, user_id):
        return self.db.fetchone("SELECT * FROM presence WHERE user_id=?", (user_id,))

    # ── stats ──
    def message_count(self) -> int:
        r = self.db.fetchone("SELECT COUNT(*) as c FROM messages")
        return r["c"] if r else 0

    def peer_count(self) -> int:
        r = self.db.fetchone("SELECT COUNT(*) as c FROM peers")
        return r["c"] if r else 0

    def get_stats(self) -> Dict:
        stats = {}
        for t in ["messages", "chats", "peers", "groups", "channels"]:
            try:
                r = self.db.fetchone(f"SELECT COUNT(*) as c FROM {t}")
                stats[t] = r["c"] if r else 0
            except:
                stats[t] = 0
        db_path = self.data_dir / "bridengine.db"
        stats["db_size_mb"] = round(db_path.stat().st_size / 1048576, 2) if db_path.exists() else 0
        return stats

    def __enter__(self): return self.open()
    def __exit__(self, *a): self.close()

# === BOSS 1: DB Migration System ===
SCHEMA_VERSION = 2

TABLES = {
    "messages": """CREATE TABLE IF NOT EXISTS messages(
        id BLOB PRIMARY KEY, chat_id BLOB, sender BLOB,
        type INTEGER, payload BLOB, ts INTEGER, edited INTEGER DEFAULT 0,
        reply_to BLOB, topic_id BLOB, ttl INTEGER DEFAULT 0,
        viewonce INTEGER DEFAULT 0, silent INTEGER DEFAULT 0
    )""",
    "messages_fts": "CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(text, content=messages, content_rowid=rowid)",
    "peers": """CREATE TABLE IF NOT EXISTS peers(
        id BLOB PRIMARY KEY, name TEXT, pubkey BLOB, 
        emoji_status TEXT, birthday TEXT, note TEXT,
        trust INTEGER DEFAULT 0, custom_photo BLOB,
        last_seen INTEGER, transport TEXT
    )""",
    "groups_table": """CREATE TABLE IF NOT EXISTS groups_table(
        id BLOB PRIMARY KEY, name TEXT, creator BLOB,
        permissions INTEGER DEFAULT 31, slowmode INTEGER DEFAULT 0,
        topic_enabled INTEGER DEFAULT 0
    )""",
    "group_members": """CREATE TABLE IF NOT EXISTS group_members(
        gid BLOB, uid BLOB, role INTEGER DEFAULT 0,
        PRIMARY KEY(gid, uid)
    )""",
    "channels": """CREATE TABLE IF NOT EXISTS channels(
        id BLOB PRIMARY KEY, name TEXT, desc TEXT, creator BLOB
    )""",
    "sessions": """CREATE TABLE IF NOT EXISTS sessions(
        id BLOB PRIMARY KEY, device TEXT, ip TEXT,
        created INTEGER, last_active INTEGER
    )""",
    "presence": """CREATE TABLE IF NOT EXISTS presence(
        peer_id BLOB PRIMARY KEY, status INTEGER,
        activity INTEGER, text TEXT, since INTEGER, updated INTEGER
    )""",
    "files": """CREATE TABLE IF NOT EXISTS files(
        id BLOB PRIMARY KEY, name TEXT, size INTEGER,
        hash BLOB, chunks INTEGER, encrypted INTEGER DEFAULT 1
    )""",
    "reactions": """CREATE TABLE IF NOT EXISTS reactions(
        msg_id BLOB, user_id BLOB, emoji TEXT,
        PRIMARY KEY(msg_id, user_id)
    )""",
    "polls": """CREATE TABLE IF NOT EXISTS polls(
        id BLOB PRIMARY KEY, chat_id BLOB, question TEXT,
        options TEXT, multi INTEGER DEFAULT 0,
        anonymous INTEGER DEFAULT 1, quiz INTEGER DEFAULT 0
    )""",
    "bookmarks": """CREATE TABLE IF NOT EXISTS bookmarks(
        msg_id BLOB PRIMARY KEY, tag TEXT DEFAULT 'saved', ts INTEGER
    )""",
    "folders": """CREATE TABLE IF NOT EXISTS folders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, filter TEXT
    )""",
    "stories": """CREATE TABLE IF NOT EXISTS stories(
        id BLOB PRIMARY KEY, author BLOB, media BLOB,
        ts INTEGER, expires INTEGER
    )""",
    "dead_drops": """CREATE TABLE IF NOT EXISTS dead_drops(
        id BLOB PRIMARY KEY, lat REAL, lon REAL, radius REAL,
        payload BLOB, creator BLOB, ts INTEGER, ttl INTEGER
    )""",
    "mesh_rooms": """CREATE TABLE IF NOT EXISTS mesh_rooms(
        id BLOB PRIMARY KEY, name TEXT, radius REAL,
        lat REAL, lon REAL, creator BLOB
    )""",
    "identities": """CREATE TABLE IF NOT EXISTS identities(
        id BLOB PRIMARY KEY, ik BLOB, spk BLOB, spk_sig BLOB,
        opk_pool BLOB, created INTEGER
    )""",
    "relay_stats": """CREATE TABLE IF NOT EXISTS relay_stats(
        peer_id BLOB PRIMARY KEY, relayed INTEGER DEFAULT 0,
        rank TEXT DEFAULT 'rookie'
    )""",
    "kv_store": """CREATE TABLE IF NOT EXISTS kv_store(
        key TEXT PRIMARY KEY, value BLOB
    )""",
    "nonce": """CREATE TABLE IF NOT EXISTS nonce(
        peer_id BLOB PRIMARY KEY, send_n INTEGER DEFAULT 0, recv_n INTEGER DEFAULT 0
    )""",
    "ble_bonded": """CREATE TABLE IF NOT EXISTS ble_bonded(
        peer_id BLOB PRIMARY KEY, device TEXT, bonded INTEGER DEFAULT 0
    )""",
}


def run_migrations(conn):
    """Create all 20+ tables, run FTS5, handle schema version."""
    for name, sql in TABLES.items():
        try:
            conn.execute(sql)
        except Exception as e:
            pass  # table exists
    conn.execute("INSERT OR IGNORE INTO kv_store(key, value) VALUES('schema_version', ?)", 
                 (str(SCHEMA_VERSION).encode(),))
    conn.commit()
