"""
engine/data/migration_boss1_25.py — DB schema for BOSS 1-25
Run: python -c "from engine.data.migration_boss1_25 import migrate; migrate('bridnet.db')"
"""
import sqlite3

SCHEMA = """
-- Messages enhanced (BOSS 1-11)
CREATE TABLE IF NOT EXISTS messages(
    mid BLOB PRIMARY KEY,
    peer BLOB NOT NULL,
    sender BLOB NOT NULL,
    text TEXT,
    ts INTEGER,
    flags INTEGER DEFAULT 0,
    reply_to BLOB,
    orig_sender BLOB,
    orig_ts INTEGER,
    edited_at INTEGER,
    disappear_ttl INTEGER DEFAULT 0,
    scheduled_at INTEGER,
    status INTEGER DEFAULT 0,
    pinned INTEGER DEFAULT 0,
    viewonce INTEGER DEFAULT 0,
    topic_id BLOB
);

-- Reactions (BOSS 5)
CREATE TABLE IF NOT EXISTS reactions(
    mid BLOB NOT NULL,
    uid BLOB NOT NULL,
    emoji TEXT NOT NULL,
    ts INTEGER,
    PRIMARY KEY(mid, uid, emoji)
);

-- Scheduled messages (BOSS 9)
CREATE TABLE IF NOT EXISTS scheduled(
    mid BLOB PRIMARY KEY,
    peer BLOB,
    data BLOB,
    send_at INTEGER
);

-- Sticker packs (BOSS 15)
CREATE TABLE IF NOT EXISTS stickerpacks(
    id BLOB PRIMARY KEY,
    name TEXT NOT NULL,
    creator BLOB
);

CREATE TABLE IF NOT EXISTS stickers(
    id BLOB PRIMARY KEY,
    packid BLOB NOT NULL,
    emoji TEXT,
    path TEXT NOT NULL,
    FOREIGN KEY(packid) REFERENCES stickerpacks(id)
);

-- Groups enhanced (BOSS 20-25)
CREATE TABLE IF NOT EXISTS groups(
    id BLOB PRIMARY KEY,
    name TEXT NOT NULL,
    creator BLOB NOT NULL,
    permissions INTEGER DEFAULT 31,
    slowmode INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS groupmembers(
    gid BLOB NOT NULL,
    uid BLOB NOT NULL,
    role INTEGER DEFAULT 0,
    PRIMARY KEY(gid, uid)
);

-- Topics (BOSS 23)
CREATE TABLE IF NOT EXISTS topics(
    id BLOB PRIMARY KEY,
    gid BLOB NOT NULL,
    name TEXT NOT NULL,
    pinned INTEGER DEFAULT 0,
    FOREIGN KEY(gid) REFERENCES groups(id)
);

-- Chat TTL settings (BOSS 8)
CREATE TABLE IF NOT EXISTS chat_settings(
    peer BLOB PRIMARY KEY,
    disappear_ttl INTEGER DEFAULT 0
);

-- Full-text search (for later)
-- CREATE VIRTUAL TABLE IF NOT EXISTS msgfts USING fts5(text, peer, content=messages, content_rowid=rowid);
"""

def migrate(db_path=':memory:'):
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn