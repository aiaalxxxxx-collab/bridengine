"""engine/groups/communities.py — Full Community System"""
from os import urandom
from time import time

class CommunityManager:
    def __init__(self, db):
        self.db = db
        db.conn.execute("""CREATE TABLE IF NOT EXISTS communities(
            id BLOB PRIMARY KEY, name TEXT, description TEXT, creator BLOB, created_at REAL, avatar BLOB)""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS community_groups(
            community_id BLOB, group_id BLOB, PRIMARY KEY(community_id, group_id))""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS community_members(
            community_id BLOB, user_id BLOB, role INT DEFAULT 0, joined_at REAL,
            PRIMARY KEY(community_id, user_id))""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS community_events(
            id BLOB PRIMARY KEY, community_id BLOB, title TEXT, description TEXT,
            event_date REAL, location TEXT, creator BLOB)""")
        db.conn.execute("""CREATE TABLE IF NOT EXISTS event_rsvp(
            event_id BLOB, user_id BLOB, status TEXT DEFAULT 'going', PRIMARY KEY(event_id, user_id))""")
        db.conn.commit()

    def create(self, name, creator, desc=""):
        cid = urandom(16)
        self.db.conn.execute("INSERT INTO communities VALUES(?,?,?,?,?,NULL)", (cid,name,desc,creator,time()))
        self.db.conn.execute("INSERT INTO community_members VALUES(?,?,3,?)", (cid,creator,time()))
        self.db.conn.commit(); return cid

    def add_group(self, cid, gid):
        self.db.conn.execute("INSERT OR IGNORE INTO community_groups VALUES(?,?)", (cid,gid)); self.db.conn.commit()

    def groups(self, cid):
        return [r[0] for r in self.db.conn.execute("SELECT group_id FROM community_groups WHERE community_id=?", (cid,)).fetchall()]

    def join(self, cid, uid):
        self.db.conn.execute("INSERT OR IGNORE INTO community_members VALUES(?,?,0,?)", (cid,uid,time())); self.db.conn.commit()

    def members(self, cid):
        return self.db.conn.execute("SELECT user_id,role FROM community_members WHERE community_id=?", (cid,)).fetchall()

    def create_event(self, cid, title, creator, event_date, desc="", location=""):
        eid = urandom(16)
        self.db.conn.execute("INSERT INTO community_events VALUES(?,?,?,?,?,?,?)", (eid,cid,title,desc,event_date,location,creator))
        self.db.conn.commit(); return eid

    def rsvp(self, eid, uid, status="going"):
        self.db.conn.execute("INSERT OR REPLACE INTO event_rsvp VALUES(?,?,?)", (eid,uid,status)); self.db.conn.commit()

    def event_attendees(self, eid):
        return self.db.conn.execute("SELECT user_id,status FROM event_rsvp WHERE event_id=?", (eid,)).fetchall()

    def get(self, cid):
        return self.db.conn.execute("SELECT * FROM communities WHERE id=?", (cid,)).fetchone()

    def list_communities(self):
        return self.db.conn.execute("SELECT * FROM communities ORDER BY created_at DESC").fetchall()
