"""
engine/data/migration_boss26_53.py — DB schema for BOSS 26-53
"""

SCHEMA = """
-- Channels (BOSS 26-28)
CREATE TABLE IF NOT EXISTS channels(
    id BLOB PRIMARY KEY, name TEXT, desc TEXT, creator BLOB);
CREATE TABLE IF NOT EXISTS channel_subs(
    cid BLOB, uid BLOB, PRIMARY KEY(cid,uid));
CREATE TABLE IF NOT EXISTS channel_posts(
    id BLOB PRIMARY KEY, cid BLOB, sender BLOB, text TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS channel_comments(
    id BLOB PRIMARY KEY, post_id BLOB, uid BLOB, text TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS channel_views(
    post_id BLOB, viewer BLOB, ts INTEGER, PRIMARY KEY(post_id,viewer));

-- Communities (BOSS 29-31)
CREATE TABLE IF NOT EXISTS communities(
    id BLOB PRIMARY KEY, name TEXT, desc TEXT, creator BLOB);
CREATE TABLE IF NOT EXISTS community_groups(
    cid BLOB, gid BLOB, PRIMARY KEY(cid,gid));
CREATE TABLE IF NOT EXISTS community_members(
    cid BLOB, uid BLOB, PRIMARY KEY(cid,uid));
CREATE TABLE IF NOT EXISTS community_announcements(
    id BLOB PRIMARY KEY, cid BLOB, text TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS community_events(
    id BLOB PRIMARY KEY, cid BLOB, title TEXT, date TEXT, location TEXT);
CREATE TABLE IF NOT EXISTS community_rsvp(
    eid BLOB, uid BLOB, status TEXT, PRIMARY KEY(eid,uid));

-- Mentions + Hashtags (BOSS 36-37)
CREATE TABLE IF NOT EXISTS mentions(
    mid BLOB, username TEXT, PRIMARY KEY(mid,username));
CREATE TABLE IF NOT EXISTS hashtags(
    mid BLOB, tag TEXT, PRIMARY KEY(mid,tag));

-- Settings (BOSS 32, 43-45)
CREATE TABLE IF NOT EXISTS settings(
    key TEXT PRIMARY KEY, value TEXT);

-- Sessions (BOSS 46)
CREATE TABLE IF NOT EXISTS sessions(
    id BLOB PRIMARY KEY, device TEXT, ip TEXT, last_active INTEGER);

-- Bots (BOSS 47-51)
CREATE TABLE IF NOT EXISTS bots(
    id BLOB PRIMARY KEY, username TEXT UNIQUE, token TEXT UNIQUE,
    owner BLOB, webhook TEXT, commands TEXT);

-- Presence (BOSS 52-53)
CREATE TABLE IF NOT EXISTS presence(
    peerid BLOB PRIMARY KEY, status INTEGER, activity INTEGER,
    text TEXT, since INTEGER, updated INTEGER);
"""

def migrate(db_path=':memory:'):
    import sqlite3
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn