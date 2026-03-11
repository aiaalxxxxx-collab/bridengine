"""
BridNet — SQLite Chat Storage
"""
import sqlite3
import time
import os
import hashlib


class ChatDB:
    def __init__(self, path: str = None):
        if path is None:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bridnet.db")
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                chat_id TEXT NOT NULL,
                sender_id TEXT NOT NULL,
                text TEXT NOT NULL,
                timestamp INTEGER NOT NULL,
                is_mine INTEGER NOT NULL DEFAULT 0,
                read INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS contacts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                public_key BLOB,
                ble_address TEXT,
                last_seen INTEGER DEFAULT 0,
                avatar_color TEXT DEFAULT '#7c5ce7'
            );
            CREATE TABLE IF NOT EXISTS keys (
                key_name TEXT PRIMARY KEY,
                key_data BLOB NOT NULL,
                created INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_msg_chat ON messages(chat_id);
            CREATE INDEX IF NOT EXISTS idx_msg_ts ON messages(timestamp);
        """)
        self.conn.commit()

    def save_message(self, chat_id: str, sender_id: str, text: str,
                     is_mine: bool = False) -> str:
        msg_id = hashlib.sha256(
            f"{chat_id}:{sender_id}:{time.time()}:{os.urandom(4).hex()}".encode()
        ).hexdigest()[:16]
        self.conn.execute(
            "INSERT INTO messages (id, chat_id, sender_id, text, timestamp, is_mine) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (msg_id, chat_id, sender_id, text, int(time.time()), int(is_mine)),
        )
        self.conn.commit()
        return msg_id

    def get_messages(self, chat_id: str, limit: int = 100) -> list:
        rows = self.conn.execute(
            "SELECT * FROM messages WHERE chat_id = ? ORDER BY rowid DESC LIMIT ?",
            (chat_id, limit),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def save_contact(self, contact_id: str, name: str,
                     public_key: bytes = None, ble_address: str = None) -> bool:
        self.conn.execute(
            "INSERT OR REPLACE INTO contacts (id, name, public_key, ble_address, last_seen) "
            "VALUES (?, ?, ?, ?, ?)",
            (contact_id, name, public_key, ble_address, int(time.time())),
        )
        self.conn.commit()
        return True

    def get_contact(self, contact_id: str) -> dict:
        row = self.conn.execute("SELECT * FROM contacts WHERE id = ?",
                                (contact_id,)).fetchone()
        return dict(row) if row else None

    def get_contacts(self) -> list:
        rows = self.conn.execute("SELECT * FROM contacts ORDER BY name").fetchall()
        return [dict(r) for r in rows]

    def mark_read(self, chat_id: str):
        self.conn.execute("UPDATE messages SET read = 1 WHERE chat_id = ?", (chat_id,))
        self.conn.commit()

    def unread_count(self, chat_id: str) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM messages WHERE chat_id = ? AND read = 0 AND is_mine = 0",
            (chat_id,),
        ).fetchone()
        return row[0] if row else 0

    def message_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

    def close(self):
        self.conn.close()
