"""engine/groups/channels.py — Full Channel System"""
from os import urandom
from time import time

class ChannelManager:
    def __init__(self, db):
        self.db = db
        db.conn.execute("""CREATE TABLE IF NOT EXISTS channels(
            id BLOB PRIMARY KEY, name TEXT, description TEXT, creator BLOB,
            created_at REAL, avatar BLOB, subscriber_count INT DEFAULT 0)""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS channel_subs(
            channel_id BLOB, user_id BLOB, joined_at REAL, PRIMARY KEY(channel_id, user_id))""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS channel_posts(
            id BLOB PRIMARY KEY, channel_id BLOB, data BLOB, ts REAL, views INT DEFAULT 0, author BLOB)""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS channel_views(
            post_id BLOB, viewer BLOB, ts REAL, PRIMARY KEY(post_id, viewer))""")
        db.conn.commit()

    def create(self, name, creator, desc=""):
        cid = urandom(16)
        self.db.conn.execute("INSERT INTO channels VALUES(?,?,?,?,?,NULL,0)", (cid,name,desc,creator,time()))
        self.db.conn.execute("INSERT INTO channel_subs VALUES(?,?,?)", (cid,creator,time()))
        self.db.conn.commit(); return cid

    def subscribe(self, cid, uid):
        self.db.conn.execute("INSERT OR IGNORE INTO channel_subs VALUES(?,?,?)", (cid,uid,time()))
        self.db.conn.execute("UPDATE channels SET subscriber_count=subscriber_count+1 WHERE id=?", (cid,))
        self.db.conn.commit()

    def unsubscribe(self, cid, uid):
        self.db.conn.execute("DELETE FROM channel_subs WHERE channel_id=? AND user_id=?", (cid,uid))
        self.db.conn.execute("UPDATE channels SET subscriber_count=MAX(0,subscriber_count-1) WHERE id=?", (cid,))
        self.db.conn.commit()

    def post(self, cid, author, data):
        pid = urandom(16)
        self.db.conn.execute("INSERT INTO channel_posts VALUES(?,?,?,?,0,?)",
            (pid,cid,data if isinstance(data,bytes) else data.encode(),time(),author))
        self.db.conn.commit(); return pid

    def view(self, post_id, viewer):
        self.db.conn.execute("INSERT OR IGNORE INTO channel_views VALUES(?,?,?)", (post_id,viewer,time()))
        self.db.conn.execute("UPDATE channel_posts SET views=views+1 WHERE id=?", (post_id,))
        self.db.conn.commit()

    def get_views(self, pid):
        r = self.db.conn.execute("SELECT views FROM channel_posts WHERE id=?", (pid,)).fetchone()
        return r[0] if r else 0

    def subscribers(self, cid):
        return [r[0] for r in self.db.conn.execute("SELECT user_id FROM channel_subs WHERE channel_id=?", (cid,)).fetchall()]

    def posts(self, cid, limit=50):
        return self.db.conn.execute("SELECT * FROM channel_posts WHERE channel_id=? ORDER BY ts DESC LIMIT ?", (cid,limit)).fetchall()

    def list_channels(self):
        return self.db.conn.execute("SELECT * FROM channels ORDER BY created_at DESC").fetchall()

    def get(self, cid):
        return self.db.conn.execute("SELECT * FROM channels WHERE id=?", (cid,)).fetchone()
