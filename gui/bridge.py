import os, sys, time, sqlite3, pickle
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)
try:
    from engine.orchestrator import BridNetOrchestrator
    HAS_ORCH = True
except ImportError: HAS_ORCH = False

class DBAdapter:
    def __init__(self, db_path="bridnet.db"):
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        for t in ["CREATE TABLE IF NOT EXISTS identity(key TEXT PRIMARY KEY, value BLOB)","CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)","CREATE TABLE IF NOT EXISTS peers(id BLOB PRIMARY KEY, pub BLOB, name TEXT, seen INT DEFAULT 0, route INT DEFAULT 0, pinned INT DEFAULT 0, archived INT DEFAULT 0, muted INT DEFAULT 0, folder TEXT)","CREATE TABLE IF NOT EXISTS messages(id BLOB PRIMARY KEY, peer BLOB, data BLOB, ts INT, outgoing INT, ack INT DEFAULT 0, reply_to BLOB, edited INT DEFAULT 0, viewonce INT DEFAULT 0)","CREATE TABLE IF NOT EXISTS groups_(id BLOB PRIMARY KEY, name TEXT, members BLOB, pinned INT DEFAULT 0, archived INT DEFAULT 0, muted INT DEFAULT 0, folder TEXT)","CREATE TABLE IF NOT EXISTS group_msgs(id BLOB PRIMARY KEY, gid BLOB, sender BLOB, data BLOB, ts INT)","CREATE TABLE IF NOT EXISTS reacts(msg_id BLOB, emoji TEXT, count INT DEFAULT 1)","CREATE TABLE IF NOT EXISTS presence(peer_id BLOB PRIMARY KEY, status INT DEFAULT 0, custom TEXT)","CREATE TABLE IF NOT EXISTS ratchets(peer_id BLOB PRIMARY KEY, state BLOB, ik_remote BLOB)","CREATE TABLE IF NOT EXISTS stories(id BLOB, author BLOB, data BLOB, ts INT, expires INT, seen INT DEFAULT 0)","CREATE TABLE IF NOT EXISTS search_history(id INTEGER PRIMARY KEY AUTOINCREMENT, query TEXT, rid BLOB, rname TEXT, rtype TEXT, ts INT)","CREATE TABLE IF NOT EXISTS ignore_list(peer_id BLOB PRIMARY KEY)","CREATE TABLE IF NOT EXISTS folders(name TEXT PRIMARY KEY)","CREATE TABLE IF NOT EXISTS privacy(key TEXT PRIMARY KEY, value TEXT)","CREATE TABLE IF NOT EXISTS usernames(id BLOB PRIMARY KEY, username TEXT)","CREATE TABLE IF NOT EXISTS totp(id INTEGER PRIMARY KEY, secret TEXT)"]:
            self._conn.execute(t)
        self._conn.commit()
    @property
    def conn(self): return self._conn
    def identity(self):
        r=self._conn.execute("SELECT value FROM identity WHERE key='main'").fetchone(); return r[0] if r else None
    def identity_dict(self):
        rows=self._conn.execute("SELECT key, value FROM identity").fetchall()
        if not rows: return None
        d={}
        for k, v in rows:
            try: d[k]=v.decode() if isinstance(v, bytes) else v
            except: d[k]=v
        return d or None
    def set_identity(self, key, value):
        if isinstance(value, str): value=value.encode()
        self._conn.execute("INSERT OR REPLACE INTO identity VALUES(?,?)", (key, value)); self._conn.commit()
    def get_identity(self, key):
        r=self._conn.execute("SELECT value FROM identity WHERE key=?", (key,)).fetchone(); return r[0] if r else None
    def get_setting(self, key, default=None):
        r=self._conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone(); return r[0] if r else default
    def set_setting(self, key, value):
        self._conn.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, str(value))); self._conn.commit()
    def peer(self, pid, pub=None, name=None):
        if pub is not None or name is not None:
            self._conn.execute("INSERT OR REPLACE INTO peers(id,pub,name,seen,route) VALUES(?,?,?,?,?)", (pid, pub or b'', name or '', int(time.time()), 0)); self._conn.commit()
        return self._conn.execute("SELECT id,pub,name,seen,route,pinned,archived,muted,folder FROM peers WHERE id=?", (pid,)).fetchone()
    def peers(self, folder=None, archived=0):
        if folder: return self._conn.execute("SELECT id,pub,name,seen,route,pinned,archived,muted,folder FROM peers WHERE folder=? AND archived=?", (folder, archived)).fetchall()
        return self._conn.execute("SELECT id,pub,name,seen,route,pinned,archived,muted,folder FROM peers WHERE archived=?", (archived,)).fetchall()
    def get_peers(self): return self._conn.execute("SELECT id,pub,name,seen,route FROM peers").fetchall()
    def msgs(self, peer_id, limit=200): return self._conn.execute("SELECT id,peer,data,ts,outgoing,ack,reply_to,edited FROM messages WHERE peer=? ORDER BY ts LIMIT ?", (peer_id, limit)).fetchall()
    def save_msg(self, mid, peer, data, ts, outgoing, ack=0, reply_to=b'', edited=0):
        if isinstance(data, str): data=data.encode()
        self._conn.execute("INSERT OR REPLACE INTO messages VALUES(?,?,?,?,?,?,?,?,0)", (mid, peer, data, ts, outgoing, ack, reply_to, edited)); self._conn.commit()
    def mark_read(self, pid): self._conn.execute("UPDATE messages SET ack=1 WHERE peer=? AND outgoing=0", (pid,)); self._conn.commit()
    def unread_count(self, pid):
        r=self._conn.execute("SELECT COUNT(*) FROM messages WHERE peer=? AND outgoing=0 AND ack=0", (pid,)).fetchone(); return r[0] if r else 0
    def delete(self, mid): self._conn.execute("DELETE FROM messages WHERE id=?", (mid,)); self._conn.commit()
    def search(self, pid, q): return self._conn.execute("SELECT id,peer,data,ts,outgoing FROM messages WHERE peer=? AND CAST(data AS TEXT) LIKE ? ORDER BY ts", (pid, '%'+q+'%')).fetchall()
    def search_all(self, q): return self._conn.execute("SELECT id,peer,data,ts,outgoing FROM messages WHERE CAST(data AS TEXT) LIKE ? ORDER BY ts", ('%'+q+'%',)).fetchall()
    def reacts(self, mid): return self._conn.execute("SELECT emoji, count FROM reacts WHERE msg_id=?", (mid,)).fetchall()
    def add_react(self, mid, emoji):
        r=self._conn.execute("SELECT count FROM reacts WHERE msg_id=? AND emoji=?", (mid, emoji)).fetchone()
        if r: self._conn.execute("UPDATE reacts SET count=? WHERE msg_id=? AND emoji=?", (r[0]+1, mid, emoji))
        else: self._conn.execute("INSERT INTO reacts VALUES(?,?,1)", (mid, emoji))
        self._conn.commit()
    def groups(self, folder=None, archived=0):
        if folder: return self._conn.execute("SELECT id,name,members,pinned,archived,muted FROM groups_ WHERE folder=? AND archived=?", (folder, archived)).fetchall()
        return self._conn.execute("SELECT id,name,members,pinned,archived,muted FROM groups_ WHERE archived=?", (archived,)).fetchall()
    def group(self, gid): return self._conn.execute("SELECT id,name,members,pinned,archived,muted FROM groups_ WHERE id=?", (gid,)).fetchone()
    def group_members(self, gid):
        r=self._conn.execute("SELECT members FROM groups_ WHERE id=?", (gid,)).fetchone()
        if not r or not r[0]: return []
        try: return pickle.loads(r[0])
        except: return []
    def group_msgs(self, gid, limit=200): return self._conn.execute("SELECT id,gid,sender,data,ts FROM group_msgs WHERE gid=? ORDER BY ts LIMIT ?", (gid, limit)).fetchall()
    def mark_read_group(self, gid): pass
    def presence_get(self, pid):
        r=self._conn.execute("SELECT status, custom FROM presence WHERE peer_id=?", (pid,)).fetchone()
        return {"status": r[0], "custom": r[1]} if r else {"status": 0, "custom": ""}
    def last_seen_text(self, pid):
        p=self.peer(pid)
        if not p or not p[3]: return "offline"
        from datetime import datetime; return datetime.fromtimestamp(p[3]).strftime("%H:%M")
    def pin_peer(self, pid, v): self._conn.execute("UPDATE peers SET pinned=? WHERE id=?", (v, pid)); self._conn.commit()
    def pin_group(self, gid, v): self._conn.execute("UPDATE groups_ SET pinned=? WHERE id=?", (v, gid)); self._conn.commit()
    def archive_peer(self, pid, v): self._conn.execute("UPDATE peers SET archived=? WHERE id=?", (v, pid)); self._conn.commit()
    def archive_group(self, gid, v): self._conn.execute("UPDATE groups_ SET archived=? WHERE id=?", (v, gid)); self._conn.commit()
    def mute_peer(self, pid, v): self._conn.execute("UPDATE peers SET muted=? WHERE id=?", (v, pid)); self._conn.commit()
    def mute_group(self, gid, v): self._conn.execute("UPDATE groups_ SET muted=? WHERE id=?", (v, gid)); self._conn.commit()
    def is_muted(self, pid):
        r=self._conn.execute("SELECT muted FROM peers WHERE id=?", (pid,)).fetchone(); return bool(r and r[0])
    def folder_add(self, n): self._conn.execute("INSERT OR IGNORE INTO folders VALUES(?)", (n,)); self._conn.commit()
    def folder_list(self): return self._conn.execute("SELECT name FROM folders").fetchall()
    def set_peer_folder(self, pid, f): self._conn.execute("UPDATE peers SET folder=? WHERE id=?", (f, pid)); self._conn.commit()
    def set_group_folder(self, gid, f): self._conn.execute("UPDATE groups_ SET folder=? WHERE id=?", (f, gid)); self._conn.commit()
    def ignore(self, pid): self._conn.execute("INSERT OR IGNORE INTO ignore_list VALUES(?)", (pid,)); self._conn.commit()
    def unignore(self, pid): self._conn.execute("DELETE FROM ignore_list WHERE peer_id=?", (pid,)); self._conn.commit()
    def is_ignored(self, pid): return bool(self._conn.execute("SELECT 1 FROM ignore_list WHERE peer_id=?", (pid,)).fetchone())
    def priv_get(self, key, default="all"):
        r=self._conn.execute("SELECT value FROM privacy WHERE key=?", (key,)).fetchone(); return r[0] if r else default
    def priv_set(self, key, val): self._conn.execute("INSERT OR REPLACE INTO privacy VALUES(?,?)", (key, val)); self._conn.commit()
    def get_username(self):
        r=self._conn.execute("SELECT username FROM usernames LIMIT 1").fetchone(); return r[0] if r else None
    def set_username(self, u):
        uid=self.get_identity('main') or b'\x00'*8; self._conn.execute("INSERT OR REPLACE INTO usernames VALUES(?,?)", (uid, u)); self._conn.commit()
    def get_totp(self):
        r=self._conn.execute("SELECT secret FROM totp LIMIT 1").fetchone(); return r[0] if r else None
    def set_totp(self, s):
        self._conn.execute("DELETE FROM totp"); self._conn.execute("INSERT INTO totp(secret) VALUES(?)", (s,)); self._conn.commit()
    def load_ratchet(self, pid): return self._conn.execute("SELECT * FROM ratchets WHERE peer_id=?", (pid,)).fetchone()
    def add_story(self, sid, author, data, ts, exp):
        self._conn.execute("INSERT INTO stories VALUES(?,?,?,?,?,0)", (sid, author, data, ts, exp)); self._conn.commit()
    def get_stories(self, author=None):
        if author: return self._conn.execute("SELECT * FROM stories WHERE author=? ORDER BY ts", (author,)).fetchall()
        return self._conn.execute("SELECT * FROM stories ORDER BY ts").fetchall()
    def mark_story_seen(self, sid): self._conn.execute("UPDATE stories SET seen=1 WHERE id=?", (sid,)); self._conn.commit()
    def delete_expired_stories(self): self._conn.execute("DELETE FROM stories WHERE expires<?", (int(time.time()),)); self._conn.commit()
    def search_history_add(self, q, rid, rn, rt): self._conn.execute("INSERT INTO search_history(query,rid,rname,rtype,ts) VALUES(?,?,?,?,?)", (q, rid, rn, rt, int(time.time()))); self._conn.commit()
    def search_history_get(self, lim=15): return self._conn.execute("SELECT rid,rname,rtype,ts FROM search_history ORDER BY ts DESC LIMIT ?", (lim,)).fetchall()
    def search_history_clear(self): self._conn.execute("DELETE FROM search_history"); self._conn.commit()
    def search_global(self, q):
        res=[]
        for r in self._conn.execute("SELECT id,name FROM peers WHERE name LIKE ?", ('%'+q+'%',)).fetchall(): res.append({"id":r[0],"name":r[1],"type":"peer"})
        for r in self._conn.execute("SELECT id,name FROM groups_ WHERE name LIKE ?", ('%'+q+'%',)).fetchall(): res.append({"id":r[0],"name":r[1],"type":"group"})
        return res
    def close(self):
        if self._conn: self._conn.close()

class NetAdapter:
    def __init__(self, db):
        self._db=db; self.id=os.urandom(8); self.my_id=self.id
        self.crypto=type('C',(),{'ik_pub':b'\x00'*32,'approve_key_change':lambda s,p,d:None})()
        self.activity=type('A',(),{'custom':'','set_online':lambda:None,'set_dnd':lambda:None,'set_invisible':lambda:None,'set_custom':lambda s:None,'_set':lambda v:None})()
        self.mesh_nodes=[]; self.mesh_latency=0
        self.on_msg=self.on_typing=self.on_react=self.on_edit=self.on_delete=None
        self.on_file_progress=self.on_file_complete=self.on_call=self.on_call_end=None
        self.on_group_msg=self.on_key_change=self.on_presence=None
        self._name_override=self._uname_override=None
    async def start_server(self):
        if self._name_override: self._db.set_identity('name', self._name_override); self._db.set_identity('main', self.id)
        if self._uname_override: self._db.set_username(self._uname_override)
    async def send_msg(self, peer_id, text, reply_to=None, destruct=None):
        mid=os.urandom(8); data=text.encode() if isinstance(text, str) else text; self._db.save_msg(mid, peer_id, data, int(time.time()), 1, 0, reply_to or b'', 0)
    async def send_typing(self, pid): pass
    async def send_react(self, pid, mid, emoji): self._db.add_react(mid, emoji)
    async def send_edit(self, pid, mid, txt):
        self._db._conn.execute("UPDATE messages SET data=?,edited=1 WHERE id=?", (txt.encode(), mid)); self._db._conn.commit()
    async def send_delete(self, pid, mid, for_all=False): self._db.delete(mid)
    async def send_forward(self, pid, sender, txt, ts): await self.send_msg(pid, txt)
    async def send_viewonce(self, pid, txt):
        mid=os.urandom(8); self._db._conn.execute("INSERT INTO messages VALUES(?,?,?,?,?,?,?,?,1)", (mid, pid, txt.encode(), int(time.time()), 1, 0, b'', 0)); self._db._conn.commit()
    async def send_file(self, pid, fp): pass
    async def group_create(self, name, members):
        gid=os.urandom(8); self._db._conn.execute("INSERT INTO groups_ VALUES(?,?,?,0,0,0,NULL)", (gid, name, pickle.dumps(members))); self._db._conn.commit()
    async def group_msg(self, gid, txt):
        mid=os.urandom(8); self._db._conn.execute("INSERT INTO group_msgs VALUES(?,?,?,?,?)", (mid, gid, self.id, txt.encode(), int(time.time()))); self._db._conn.commit()
    async def kick_member(self, gid, uid): pass
    async def ensure_e2e(self, pid): pass
    async def shutdown_presence(self): pass

class EngineBridge:
    DBShim=DBAdapter; NetShim=NetAdapter
    def __init__(self, db_path="bridnet.db"):
        self.db_adapter=DBAdapter(db_path); self.net_adapter=NetAdapter(self.db_adapter)
        if HAS_ORCH:
            try: self.orchestrator=BridNetOrchestrator(my_name="User", db_path=db_path); self.net_adapter.id=bytes.fromhex(self.orchestrator.my_id)[:8]; self.net_adapter.my_id=self.net_adapter.id
            except Exception as e: print(f"[bridge] Orch fail: {e}"); self.orchestrator=None
        else: self.orchestrator=None
