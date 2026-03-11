"""
engine/social/channels.py — BOSS 26-28: Channels with comments + analytics + DM
"""
import os, time

class Channel:
    def __init__(self, cid, name, desc='', creator=b''):
        self.cid = cid
        self.name = name
        self.desc = desc
        self.creator = creator

class ChannelManager:
    T_CHAN_CREATE = 85
    T_CHAN_POST = 86
    T_CHAN_SUB = 87
    T_CHAN_DM = 88

    def __init__(self, db, net=None):
        self.db = db
        self.net = net

    # BOSS 26: Core channel ops
    def create(self, name, desc, creator):
        cid = os.urandom(16)
        self.db.execute(
            "INSERT INTO channels(id,name,desc,creator) VALUES(?,?,?,?)",
            (cid, name, desc, creator))
        self.db.execute(
            "INSERT INTO channel_subs(cid,uid) VALUES(?,?)", (cid, creator))
        return Channel(cid, name, desc, creator)

    def subscribe(self, cid, uid):
        self.db.execute(
            "INSERT OR IGNORE INTO channel_subs(cid,uid) VALUES(?,?)", (cid, uid))

    def unsubscribe(self, cid, uid):
        self.db.execute(
            "DELETE FROM channel_subs WHERE cid=? AND uid=?", (cid, uid))

    def get_subscribers(self, cid):
        return [r[0] for r in self.db.query(
            "SELECT uid FROM channel_subs WHERE cid=?", (cid,))]

    def post(self, cid, sender, text):
        if not self._is_admin(cid, sender):
            raise PermissionError("Only admin can post")
        pid = os.urandom(16)
        self.db.execute(
            "INSERT INTO channel_posts(id,cid,sender,text,ts) VALUES(?,?,?,?,?)",
            (pid, cid, sender, text, int(time.time())))
        self._record_view(pid, sender)
        if self.net:
            for uid in self.get_subscribers(cid):
                if uid != sender:
                    self.net.send_raw(uid, text.encode())
        return pid

    def _is_admin(self, cid, uid):
        r = self.db.query("SELECT creator FROM channels WHERE id=?", (cid,))
        return r and r[0][0] == uid

    # BOSS 27: Comments thread
    def comment(self, post_id, uid, text, discussion_gid=None):
        cid = os.urandom(16)
        self.db.execute(
            "INSERT INTO channel_comments(id,post_id,uid,text,ts) VALUES(?,?,?,?,?)",
            (cid, post_id, uid, text, int(time.time())))
        return cid

    def get_comments(self, post_id):
        return self.db.query(
            "SELECT id,uid,text,ts FROM channel_comments WHERE post_id=? ORDER BY ts",
            (post_id,))

    # BOSS 28: Analytics
    def _record_view(self, post_id, viewer):
        self.db.execute(
            "INSERT OR IGNORE INTO channel_views(post_id,viewer,ts) VALUES(?,?,?)",
            (post_id, viewer, int(time.time())))

    def view_post(self, post_id, viewer):
        self._record_view(post_id, viewer)

    def get_stats(self, post_id):
        r = self.db.query(
            "SELECT COUNT(*) FROM channel_views WHERE post_id=?", (post_id,))
        return {'views': r[0][0] if r else 0}

    def get_channel_stats(self, cid):
        subs = self.db.query(
            "SELECT COUNT(*) FROM channel_subs WHERE cid=?", (cid,))
        posts = self.db.query(
            "SELECT COUNT(*) FROM channel_posts WHERE cid=?", (cid,))
        return {
            'subscribers': subs[0][0] if subs else 0,
            'posts': posts[0][0] if posts else 0,
        }