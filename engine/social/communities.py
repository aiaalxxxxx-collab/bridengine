"""
engine/social/communities.py — BOSS 29-31: Communities + Announcements + Events
"""
import os, time

class Community:
    def __init__(self, cid, name, desc='', creator=b''):
        self.cid = cid
        self.name = name
        self.desc = desc
        self.creator = creator

class Event:
    def __init__(self, eid, cid, title, date, location=''):
        self.eid = eid
        self.cid = cid
        self.title = title
        self.date = date
        self.location = location

class CommunityManager:
    T_COMMUNITY_CREATE = 100
    T_COMMUNITY_INVITE = 101
    T_COMMUNITY_ANNOUNCE = 102
    T_COMMUNITY_EVENT = 103
    MAX_GROUPS = 100

    def __init__(self, db, net=None):
        self.db = db
        self.net = net

    # BOSS 29: Create community
    def create(self, name, desc, creator):
        cid = os.urandom(16)
        self.db.execute(
            "INSERT INTO communities(id,name,desc,creator) VALUES(?,?,?,?)",
            (cid, name, desc, creator))
        self.db.execute(
            "INSERT INTO community_members(cid,uid) VALUES(?,?)", (cid, creator))
        return Community(cid, name, desc, creator)

    def add_group(self, cid, gid, by_uid):
        if not self._is_creator(cid, by_uid):
            raise PermissionError("Only creator")
        count = self.db.query(
            "SELECT COUNT(*) FROM community_groups WHERE cid=?", (cid,))
        if count and count[0][0] >= self.MAX_GROUPS:
            raise ValueError(f"Max {self.MAX_GROUPS} groups")
        self.db.execute(
            "INSERT OR IGNORE INTO community_groups(cid,gid) VALUES(?,?)", (cid, gid))

    def invite_member(self, cid, uid):
        self.db.execute(
            "INSERT OR IGNORE INTO community_members(cid,uid) VALUES(?,?)", (cid, uid))

    def get_members(self, cid):
        return [r[0] for r in self.db.query(
            "SELECT uid FROM community_members WHERE cid=?", (cid,))]

    def get_groups(self, cid):
        return [r[0] for r in self.db.query(
            "SELECT gid FROM community_groups WHERE cid=?", (cid,))]

    def _is_creator(self, cid, uid):
        r = self.db.query("SELECT creator FROM communities WHERE id=?", (cid,))
        return r and r[0][0] == uid

    # BOSS 30: Announcements
    def announce(self, cid, sender, text):
        if not self._is_creator(cid, sender):
            raise PermissionError("Only creator can announce")
        aid = os.urandom(16)
        self.db.execute(
            "INSERT INTO community_announcements(id,cid,text,ts) VALUES(?,?,?,?)",
            (aid, cid, text, int(time.time())))
        if self.net:
            for uid in self.get_members(cid):
                if uid != sender:
                    self.net.send_raw(uid, text.encode())
        return aid

    # BOSS 31: Events + RSVP
    def create_event(self, cid, title, date, location, by_uid):
        if not self._is_creator(cid, by_uid):
            raise PermissionError("Only creator")
        eid = os.urandom(16)
        self.db.execute(
            "INSERT INTO community_events(id,cid,title,date,location) VALUES(?,?,?,?,?)",
            (eid, cid, title, date, location))
        return Event(eid, cid, title, date, location)

    def rsvp(self, eid, uid, status):
        if status not in ('going', 'maybe', 'not_going'):
            raise ValueError(f"Invalid RSVP: {status}")
        self.db.execute(
            "INSERT OR REPLACE INTO community_rsvp(eid,uid,status) VALUES(?,?,?)",
            (eid, uid, status))

    def get_rsvp(self, eid):
        rows = self.db.query(
            "SELECT uid,status FROM community_rsvp WHERE eid=?", (eid,))
        result = {'going': [], 'maybe': [], 'not_going': []}
        for uid, st in rows:
            result.get(st, []).append(uid)
        return result