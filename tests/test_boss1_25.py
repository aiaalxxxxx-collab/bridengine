"""
tests/test_boss1_25.py — Tests for BOSS 1-25
"""
import pytest, os, time, sys, sqlite3

# ── Minimal DB mock ──────────────────────────────────────────────────────────
class MockDB:
    def __init__(self):
        self.conn = sqlite3.connect(':memory:')
        from engine.data.migration_boss1_25 import SCHEMA
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        self.my_id = os.urandom(8)
        self._messages = {}
        self._reactions = {}

    def execute(self, sql, params=()):
        self.conn.execute(sql, params)
        self.conn.commit()

    def query(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

    def save_message(self, msg):
        self._messages[msg.mid] = msg
        self.execute(
            "INSERT OR REPLACE INTO messages(mid,peer,sender,text,ts,flags,"
            "reply_to,edited_at,disappear_ttl,pinned,viewonce) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (msg.mid, msg.peer, msg.sender, msg.text, msg.ts, int(msg.flags),
             msg.reply_to, msg.edited_at, msg.disappear_ttl, int(msg.pinned), 0)
        )

    def get_message(self, mid):
        return self._messages.get(mid)

    def update_message(self, msg):
        self._messages[msg.mid] = msg

    def delete_message(self, mid):
        self._messages.pop(mid, None)
        self.execute("DELETE FROM messages WHERE mid=?", (mid,))

    def add_reaction(self, mid, uid, emoji):
        self.execute("INSERT OR IGNORE INTO reactions(mid,uid,emoji,ts) VALUES(?,?,?,?)",
                      (mid, uid, emoji, int(time.time())))

    def remove_reaction(self, mid, uid, emoji):
        self.execute("DELETE FROM reactions WHERE mid=? AND uid=? AND emoji=?",
                      (mid, uid, emoji))

    def get_reaction(self, mid, uid, emoji):
        r = self.query("SELECT 1 FROM reactions WHERE mid=? AND uid=? AND emoji=?",
                        (mid, uid, emoji))
        return bool(r)

    def get_reactions(self, mid):
        rows = self.query("SELECT mid,uid,emoji FROM reactions WHERE mid=?", (mid,))
        return [{'mid':r[0],'uid':r[1],'emoji':r[2]} for r in rows]

    def get_reactors(self, mid, emoji):
        return [r[0] for r in self.query(
            "SELECT uid FROM reactions WHERE mid=? AND emoji=?", (mid, emoji))]

    def mark_read(self, mid):
        msg = self._messages.get(mid)
        if msg: msg.status = 3

    def get_expired_messages(self, now):
        return [mid for mid, m in self._messages.items()
                if m.disappear_ttl > 0 and m.ts + m.disappear_ttl <= now]

    def save_scheduled(self, msg):
        self.execute("INSERT INTO scheduled(mid,peer,data,send_at) VALUES(?,?,?,?)",
                      (msg.mid, msg.peer, msg.text.encode(), msg.scheduled_at))

    def get_ready_scheduled(self, now):
        return []

    def remove_scheduled(self, mid):
        self.execute("DELETE FROM scheduled WHERE mid=?", (mid,))

    def get_all_scheduled(self):
        return self.query("SELECT * FROM scheduled")

    def get_pinned(self, peer):
        return [m for m in self._messages.values() if m.peer == peer and m.pinned]

    def pin_message(self, mid):
        m = self._messages.get(mid)
        if m: m.pinned = True

    def unpin_message(self, mid):
        m = self._messages.get(mid)
        if m: m.pinned = False

    def set_chat_ttl(self, peer, ttl):
        self.execute("INSERT OR REPLACE INTO chat_settings(peer,disappear_ttl) VALUES(?,?)",
                      (peer, ttl))

    def get_chat_ttl(self, peer):
        r = self.query("SELECT disappear_ttl FROM chat_settings WHERE peer=?", (peer,))
        return r[0][0] if r else 0


# ── BOSS 1: Reply ────────────────────────────────────────────────────────────
class TestBoss1Reply:
    def test_send_reply(self):
        from engine.chat.messaging import MessagingCore, MsgFlag
        db = MockDB()
        mc = MessagingCore(db)
        msg1 = mc.send(b'\x01'*8, "Hello")
        msg2 = mc.send(b'\x01'*8, "Reply!", reply_to=msg1.mid)
        assert msg2.reply_to == msg1.mid
        assert msg2.flags & MsgFlag.REPLY

# ── BOSS 2: Forward ─────────────────────────────────────────────────────────
class TestBoss2Forward:
    def test_forward(self):
        from engine.chat.messaging import MessagingCore, MsgFlag
        db = MockDB()
        mc = MessagingCore(db)
        msg1 = mc.send(b'\x01'*8, "Original")
        fwd = mc.forward(msg1, b'\x02'*8)
        assert fwd.flags & MsgFlag.FORWARD
        assert fwd.orig_sender == db.my_id
        assert fwd.text == "Original"

# ── BOSS 3: Edit ────────────────────────────────────────────────────────────
class TestBoss3Edit:
    def test_edit(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Typo")
        edited = mc.edit(msg.mid, "Fixed")
        assert edited.text == "Fixed"
        assert edited.edited_at is not None

    def test_edit_other_fails(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Hello")
        msg.sender = b'\xff'*8  # pretend someone else
        with pytest.raises(PermissionError):
            mc.edit(msg.mid, "Hack")

# ── BOSS 4: Delete ──────────────────────────────────────────────────────────
class TestBoss4Delete:
    def test_delete(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Goodbye")
        mc.delete(msg.mid)
        assert db.get_message(msg.mid) is None

# ── BOSS 5: Reactions ───────────────────────────────────────────────────────
class TestBoss5Reactions:
    def test_react_toggle(self):
        from engine.chat.reactions import ReactionManager
        db = MockDB()
        rm = ReactionManager(db)
        mid = os.urandom(16)
        uid = os.urandom(8)
        assert rm.toggle(mid, uid, '👍') == 'add'
        assert rm.toggle(mid, uid, '👍') == 'remove'

    def test_summary(self):
        from engine.chat.reactions import ReactionManager
        db = MockDB()
        rm = ReactionManager(db)
        mid = os.urandom(16)
        rm.toggle(mid, b'\x01'*8, '👍')
        rm.toggle(mid, b'\x02'*8, '👍')
        rm.toggle(mid, b'\x03'*8, '❤️')
        s = rm.get_summary(mid)
        assert s['👍'] == 2
        assert s['❤️'] == 1

# ── BOSS 6: Typing ──────────────────────────────────────────────────────────
class TestBoss6Typing:
    def test_throttle(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        assert mc.send_typing(b'\x01'*8) == True
        assert mc.send_typing(b'\x01'*8) == False  # throttled

# ── BOSS 7: Read Receipts ───────────────────────────────────────────────────
class TestBoss7ReadReceipts:
    def test_mark_read(self):
        from engine.chat.messaging import MessagingCore, MsgStatus
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Read me")
        mc.mark_read(b'\x01'*8, msg.mid)
        assert db.get_message(msg.mid).status == MsgStatus.READ

# ── BOSS 8: Disappearing ────────────────────────────────────────────────────
class TestBoss8Disappearing:
    def test_cleanup(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Poof", disappear_ttl=1)
        msg.ts = int(time.time()) - 10  # expired
        db._messages[msg.mid] = msg
        n = mc.cleanup_expired()
        assert n >= 1

# ── BOSS 9: Scheduled ───────────────────────────────────────────────────────
class TestBoss9Scheduled:
    def test_schedule_future(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        future = int(time.time()) + 3600
        msg = mc.send(b'\x01'*8, "Later", scheduled_at=future)
        assert msg.scheduled_at == future
        assert len(db.get_all_scheduled()) == 1

# ── BOSS 10: Silent ─────────────────────────────────────────────────────────
class TestBoss10Silent:
    def test_silent_flag(self):
        from engine.chat.messaging import MessagingCore, MsgFlag
        db = MockDB()
        mc = MessagingCore(db)
        msg = mc.send(b'\x01'*8, "Shh", silent=True)
        assert msg.flags & MsgFlag.SILENT

# ── BOSS 11: Pin ────────────────────────────────────────────────────────────
class TestBoss11Pin:
    def test_pin_max3(self):
        from engine.chat.messaging import MessagingCore
        db = MockDB()
        mc = MessagingCore(db)
        peer = b'\x01'*8
        msgs = [mc.send(peer, f"Pin {i}") for i in range(4)]
        for m in msgs[:3]:
            mc.pin(peer, m.mid)
        with pytest.raises(ValueError):
            mc.pin(peer, msgs[3].mid)

# ── BOSS 12: File Transfer ──────────────────────────────────────────────────
class TestBoss12FileTransfer:
    def test_chunk_roundtrip(self):
        from engine.chat.fileshare import FileChunk
        c = FileChunk(b'\xaa'*16, 0, 10, b'hello world')
        raw = c.to_bytes()
        c2 = FileChunk.from_bytes(raw)
        assert c2.data == b'hello world'
        assert c2.seq == 0
        assert c2.total == 10

# ── BOSS 15: Stickers ───────────────────────────────────────────────────────
class TestBoss15Stickers:
    def test_create_pack(self):
        from engine.media.stickers import StickerManager
        db = MockDB()
        sm = StickerManager(db)
        pack = sm.create_pack("Memes", b'\x01'*8)
        assert pack.name == "Memes"
        s = sm.add_sticker(pack.pack_id, '😂', '/stickers/laugh.webp')
        results = sm.get_stickers(pack.pack_id)
        assert len(results) == 1

# ── BOSS 17: Voice Waveform ─────────────────────────────────────────────────
class TestBoss17Voice:
    def test_waveform(self):
        from engine.media.voice import VoiceRecorder
        wf = VoiceRecorder.compute_waveform('/nonexistent.wav', bars=32)
        assert len(wf) == 32  # returns zeros for missing file

# ── BOSS 20: Admin Roles ────────────────────────────────────────────────────
class TestBoss20AdminRoles:
    def test_create_group(self):
        from engine.chat.groups import GroupManager, Role
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        g = gm.create(name="Test Group", creator=creator)
        assert gm.get_role(g.gid, creator) == Role.CREATOR

    def test_set_role(self):
        from engine.chat.groups import GroupManager, Role
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        member = os.urandom(8)
        g = gm.create("G", creator)
        gm.add_member(g.gid, member, creator)
        gm.set_role(g.gid, member, Role.MOD, creator)
        assert gm.get_role(g.gid, member) == Role.MOD

# ── BOSS 21: Permissions ────────────────────────────────────────────────────
class TestBoss21Permissions:
    def test_check_perm(self):
        from engine.chat.groups import GroupManager, Perm
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        g = gm.create("G", creator)
        assert gm.check_permission(g.gid, creator, Perm.CAN_MSG) == True

# ── BOSS 22: Anti-spam ──────────────────────────────────────────────────────
class TestBoss22AntiSpam:
    def test_spam_detection(self):
        from engine.chat.groups import GroupManager
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        spammer = os.urandom(8)
        g = gm.create("G", creator)
        gm.add_member(g.gid, spammer, creator)
        for i in range(5):
            gm.check_spam(g.gid, spammer)
        assert gm.check_spam(g.gid, spammer) == True  # 6th = spam

    def test_url_spam(self):
        from engine.chat.groups import GroupManager
        assert GroupManager.check_url_spam("check https://a.com https://b.com https://c.com") == True
        assert GroupManager.check_url_spam("check https://a.com") == False

# ── BOSS 23: Topics ─────────────────────────────────────────────────────────
class TestBoss23Topics:
    def test_create_topic(self):
        from engine.chat.groups import GroupManager
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        g = gm.create("G", creator)
        t = gm.create_topic(g.gid, "General", creator)
        topics = gm.get_topics(g.gid)
        assert len(topics) == 1
        assert topics[0].name == "General"

# ── BOSS 24: Slow Mode ──────────────────────────────────────────────────────
class TestBoss24SlowMode:
    def test_slowmode(self):
        from engine.chat.groups import GroupManager
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        member = os.urandom(8)
        g = gm.create("G", creator)
        gm.add_member(g.gid, member, creator)
        gm.set_slowmode(g.gid, 60, creator)
        assert gm.check_slowmode(g.gid, member) == True  # first msg ok
        assert gm.check_slowmode(g.gid, member) == False  # too fast

# ── BOSS 25: Group Send with all checks ─────────────────────────────────────
class TestBoss25GroupSend:
    def test_send_group_msg(self):
        from engine.chat.groups import GroupManager
        db = MockDB()
        gm = GroupManager(db)
        creator = os.urandom(8)
        g = gm.create("G", creator)
        enc = gm.send_group_msg(g.gid, creator, "Hello group!")
        assert enc == b"Hello group!"