"""
BridNet — Offline Message Queue (DTN: Delay-Tolerant Networking)
Store-Carry-Forward: messages wait until recipient appears in BLE range.
This is what makes BridNet unique — NOBODY else has this.
"""
import time
import hashlib
import os
import sqlite3
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import IntEnum


class MessageStatus(IntEnum):
    QUEUED = 0        # waiting to be sent
    SENDING = 1       # currently transmitting
    DELIVERED = 2     # ACK received
    EXPIRED = 3       # TTL expired
    FAILED = 4        # permanent failure


@dataclass
class QueuedMessage:
    """A message waiting for delivery."""
    msg_id: str
    recipient_id: str
    recipient_name: str
    encrypted_payload: bytes  # already encrypted
    created_at: float
    ttl_seconds: float        # how long to keep trying
    status: MessageStatus = MessageStatus.QUEUED
    attempts: int = 0
    last_attempt: float = 0.0
    delivered_at: float = 0.0
    priority: int = 5         # 1=highest, 10=lowest


class OfflineMessageQueue:
    """
    DTN Store-Carry-Forward message queue.

    Flow:
    1. User sends message to offline peer → stored in queue
    2. Background: check if peer appears in BLE range
    3. Peer found → deliver all queued messages
    4. ACK received → mark as delivered
    5. TTL expired → mark as expired, notify user
    """

    DEFAULT_TTL = 7 * 24 * 3600  # 7 days
    MAX_QUEUE_SIZE = 1000
    RETRY_INTERVAL = 10.0  # seconds between delivery attempts

    def __init__(self, db_path: str = ":memory:"):
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._init_db()
        self._callbacks: Dict[str, list] = {
            "on_delivered": [],
            "on_expired": [],
            "on_queued": [],
        }

    def _init_db(self):
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS offline_queue (
                msg_id TEXT PRIMARY KEY,
                recipient_id TEXT NOT NULL,
                recipient_name TEXT DEFAULT '',
                encrypted_payload BLOB NOT NULL,
                created_at REAL NOT NULL,
                ttl_seconds REAL NOT NULL,
                status INTEGER NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0,
                last_attempt REAL DEFAULT 0,
                delivered_at REAL DEFAULT 0,
                priority INTEGER DEFAULT 5
            );
            CREATE INDEX IF NOT EXISTS idx_queue_recipient 
                ON offline_queue(recipient_id, status);
            CREATE INDEX IF NOT EXISTS idx_queue_status 
                ON offline_queue(status);
        """)
        self.db.commit()

    def enqueue(self, recipient_id: str, encrypted_payload: bytes,
                recipient_name: str = "", ttl: float = None,
                priority: int = 5) -> QueuedMessage:
        """Add a message to the offline queue."""
        msg_id = hashlib.sha256(
            f"{recipient_id}:{time.time()}:{os.urandom(8).hex()}".encode()
        ).hexdigest()[:16]

        msg = QueuedMessage(
            msg_id=msg_id,
            recipient_id=recipient_id,
            recipient_name=recipient_name,
            encrypted_payload=encrypted_payload,
            created_at=time.time(),
            ttl_seconds=ttl or self.DEFAULT_TTL,
            priority=priority,
        )

        self.db.execute(
            """INSERT INTO offline_queue 
               (msg_id, recipient_id, recipient_name, encrypted_payload,
                created_at, ttl_seconds, status, priority)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (msg.msg_id, msg.recipient_id, msg.recipient_name,
             msg.encrypted_payload, msg.created_at, msg.ttl_seconds,
             int(msg.status), msg.priority),
        )
        self.db.commit()
        self._fire("on_queued", msg)
        return msg

    def get_pending_for(self, recipient_id: str) -> List[QueuedMessage]:
        """Get all pending messages for a specific recipient."""
        rows = self.db.execute(
            """SELECT * FROM offline_queue 
               WHERE recipient_id = ? AND status = ?
               ORDER BY priority ASC, created_at ASC""",
            (recipient_id, int(MessageStatus.QUEUED)),
        ).fetchall()
        return [self._row_to_msg(r) for r in rows]

    def get_all_pending(self) -> List[QueuedMessage]:
        """Get all pending messages across all recipients."""
        rows = self.db.execute(
            """SELECT * FROM offline_queue WHERE status = ?
               ORDER BY priority ASC, created_at ASC""",
            (int(MessageStatus.QUEUED),),
        ).fetchall()
        return [self._row_to_msg(r) for r in rows]

    def mark_sending(self, msg_id: str) -> bool:
        """Mark message as currently being sent."""
        self.db.execute(
            """UPDATE offline_queue SET status = ?, attempts = attempts + 1,
               last_attempt = ? WHERE msg_id = ?""",
            (int(MessageStatus.SENDING), time.time(), msg_id),
        )
        self.db.commit()
        return True

    def mark_delivered(self, msg_id: str) -> bool:
        """Mark message as successfully delivered."""
        self.db.execute(
            """UPDATE offline_queue SET status = ?, delivered_at = ?
               WHERE msg_id = ?""",
            (int(MessageStatus.DELIVERED), time.time(), msg_id),
        )
        self.db.commit()
        msg = self.get_message(msg_id)
        if msg:
            self._fire("on_delivered", msg)
        return True

    def mark_failed(self, msg_id: str) -> bool:
        """Mark message as permanently failed."""
        self.db.execute(
            "UPDATE offline_queue SET status = ? WHERE msg_id = ?",
            (int(MessageStatus.FAILED), msg_id),
        )
        self.db.commit()
        return True

    def get_message(self, msg_id: str) -> Optional[QueuedMessage]:
        row = self.db.execute(
            "SELECT * FROM offline_queue WHERE msg_id = ?", (msg_id,)
        ).fetchone()
        return self._row_to_msg(row) if row else None

    def cleanup_expired(self) -> int:
        """Check and expire old messages. Returns count expired."""
        now = time.time()
        rows = self.db.execute(
            """SELECT * FROM offline_queue WHERE status IN (?, ?)""",
            (int(MessageStatus.QUEUED), int(MessageStatus.SENDING)),
        ).fetchall()

        expired_count = 0
        for row in rows:
            msg = self._row_to_msg(row)
            if now - msg.created_at > msg.ttl_seconds:
                self.db.execute(
                    "UPDATE offline_queue SET status = ? WHERE msg_id = ?",
                    (int(MessageStatus.EXPIRED), msg.msg_id),
                )
                expired_count += 1
                self._fire("on_expired", msg)

        if expired_count:
            self.db.commit()
        return expired_count

    def on_peer_discovered(self, peer_id: str) -> List[QueuedMessage]:
        """
        Called when a peer appears in BLE range.
        Returns list of messages ready to deliver.
        This is the MAGIC moment — queued messages finally get sent.
        """
        pending = self.get_pending_for(peer_id)
        ready = []
        now = time.time()
        for msg in pending:
            # Check if enough time since last attempt
            if now - msg.last_attempt >= self.RETRY_INTERVAL:
                ready.append(msg)
        return ready

    def get_queue_stats(self) -> dict:
        """Queue statistics for UI."""
        rows = self.db.execute(
            """SELECT status, COUNT(*) as cnt 
               FROM offline_queue GROUP BY status"""
        ).fetchall()
        stats = {s.name.lower(): 0 for s in MessageStatus}
        for row in rows:
            status_name = MessageStatus(row["status"]).name.lower()
            stats[status_name] = row["cnt"]
        stats["total"] = sum(stats.values())
        return stats

    def get_recipient_stats(self) -> List[dict]:
        """Per-recipient queue stats."""
        rows = self.db.execute(
            """SELECT recipient_id, recipient_name, COUNT(*) as pending,
                      MIN(created_at) as oldest
               FROM offline_queue WHERE status = ?
               GROUP BY recipient_id
               ORDER BY pending DESC""",
            (int(MessageStatus.QUEUED),),
        ).fetchall()
        return [
            {
                "recipient_id": r["recipient_id"],
                "name": r["recipient_name"],
                "pending": r["pending"],
                "oldest_age_hours": round((time.time() - r["oldest"]) / 3600, 1),
            }
            for r in rows
        ]

    def purge_delivered(self, older_than: float = 86400) -> int:
        """Remove delivered messages older than threshold."""
        cutoff = time.time() - older_than
        cursor = self.db.execute(
            """DELETE FROM offline_queue 
               WHERE status = ? AND delivered_at < ?""",
            (int(MessageStatus.DELIVERED), cutoff),
        )
        self.db.commit()
        return cursor.rowcount

    def on(self, event: str, callback):
        """Register callback for events: on_delivered, on_expired, on_queued."""
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    def _fire(self, event: str, msg: QueuedMessage):
        for cb in self._callbacks.get(event, []):
            try:
                cb(msg)
            except Exception:
                pass

    def _row_to_msg(self, row) -> QueuedMessage:
        return QueuedMessage(
            msg_id=row["msg_id"],
            recipient_id=row["recipient_id"],
            recipient_name=row["recipient_name"],
            encrypted_payload=row["encrypted_payload"],
            created_at=row["created_at"],
            ttl_seconds=row["ttl_seconds"],
            status=MessageStatus(row["status"]),
            attempts=row["attempts"],
            last_attempt=row["last_attempt"],
            delivered_at=row["delivered_at"],
            priority=row["priority"],
        )

    def close(self):
        self.db.close()
