"""
tests/test_boss26_53.py — Tests for BOSS 26-53
"""
import pytest, os, time, sqlite3

class MockDB:
    def __init__(self):
        self.conn = sqlite3.connect(':memory:')
        from engine.data.migration_boss1_25 import SCHEMA as S1
        from engine.data.migration_boss26_53 import SCHEMA as S2
        self.conn.executescript(S1)
        self.conn.executescript(S2)
        self.conn.commit()
        self.my_id = os.urandom(8)
    def execute(self, sql, params=()):
        self.conn.execute(sql, params); self.conn.commit()
    def query(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

# ── BOSS 26: Channels ────────────────────────────────────────────────────
class TestBoss26Channels:
    def test_create_and_post(self):
        from engine.social.channels import ChannelManager
        db = MockDB()
        cm = ChannelManager(db)
        creator = os.urandom(8)
        ch = cm.create("News", "Daily news", creator)
        pid = cm.post(ch.cid, creator, "Hello subscribers!")
        assert pid is not None
        assert cm.get_channel_stats(ch.cid)['posts'] == 1

    def test_subscribe(self):
        from engine.social.channels import ChannelManager
        db = MockDB()
        cm = ChannelManager(db)
        creator = os.urandom(8)
        ch = cm.create("Ch", "", creator)
        user = os.urandom(8)
        cm.subscribe(ch.cid, user)
        assert len(cm.get_subscribers(ch.cid)) == 2

# ── BOSS 27: Comments ───────────────────────────────────────────────────
class TestBoss27Comments:
    def test_comment(self):
        from engine.social.channels import ChannelManager
        db = MockDB()
        cm = ChannelManager(db)
        creator = os.urandom(8)
        ch = cm.create("Ch", "", creator)
        pid = cm.post(ch.cid, creator, "Post")
        cm.comment(pid, os.urandom(8), "Nice!")
        assert len(cm.get_comments(pid)) == 1

# ── BOSS 28: Analytics ──────────────────────────────────────────────────
class TestBoss28Analytics:
    def test_views(self):
        from engine.social.channels import ChannelManager
        db = MockDB()
        cm = ChannelManager(db)
        creator = os.urandom(8)
        ch = cm.create("Ch", "", creator)
        pid = cm.post(ch.cid, creator, "Post")
        cm.view_post(pid, os.urandom(8))
        cm.view_post(pid, os.urandom(8))
        assert cm.get_stats(pid)['views'] == 3  # creator + 2

# ── BOSS 29: Community ──────────────────────────────────────────────────
class TestBoss29Community:
    def test_create(self):
        from engine.social.communities import CommunityManager
        db = MockDB()
        cm = CommunityManager(db)
        creator = os.urandom(8)
        c = cm.create("MyCom", "desc", creator)
        assert len(cm.get_members(c.cid)) == 1

    def test_add_group(self):
        from engine.social.communities import CommunityManager
        db = MockDB()
        cm = CommunityManager(db)
        creator = os.urandom(8)
        c = cm.create("C", "", creator)
        cm.add_group(c.cid, os.urandom(16), creator)
        assert len(cm.get_groups(c.cid)) == 1

# ── BOSS 30: Announcements ──────────────────────────────────────────────
class TestBoss30Announce:
    def test_announce(self):
        from engine.social.communities import CommunityManager
        db = MockDB()
        cm = CommunityManager(db)
        creator = os.urandom(8)
        c = cm.create("C", "", creator)
        aid = cm.announce(c.cid, creator, "Big news!")
        assert aid is not None

# ── BOSS 31: Events + RSVP ──────────────────────────────────────────────
class TestBoss31Events:
    def test_event_rsvp(self):
        from engine.social.communities import CommunityManager
        db = MockDB()
        cm = CommunityManager(db)
        creator = os.urandom(8)
        c = cm.create("C", "", creator)
        e = cm.create_event(c.cid, "Party", "2026-03-15", "Yakutsk", creator)
        cm.rsvp(e.eid, os.urandom(8), 'going')
        cm.rsvp(e.eid, os.urandom(8), 'maybe')
        rsvp = cm.get_rsvp(e.eid)
        assert len(rsvp['going']) == 1
        assert len(rsvp['maybe']) == 1

# ── BOSS 32: Themes ─────────────────────────────────────────────────────
class TestBoss32Themes:
    def test_switch(self):
        from engine.social.themes import ThemeManager
        tm = ThemeManager()
        t = tm.switch('whatsapp')
        assert t['primary'] == '#25D366'
        assert 'dark' in tm.available

# ── BOSS 33: Link Preview ───────────────────────────────────────────────
class TestBoss33LinkPreview:
    def test_find_urls(self):
        from engine.social.linkpreview import LinkPreviewFetcher
        urls = LinkPreviewFetcher.find_urls("Check https://github.com and https://bridnet.app")
        assert len(urls) == 2

# ── BOSS 36: Mentions ───────────────────────────────────────────────────
class TestBoss36Mentions:
    def test_parse(self):
        from engine.social.mentions import MentionParser
        r = MentionParser.parse_all("Hey @Aysen check #bridnet")
        assert 'Aysen' in r['mentions']
        assert 'bridnet' in r['hashtags']

    def test_save_and_autocomplete(self):
        from engine.social.mentions import MentionManager
        db = MockDB()
        mm = MentionManager(db)
        mm.save_mentions(os.urandom(16), "Hello @Aysen @Misha")
        results = mm.autocomplete("Ay")
        assert 'Aysen' in results

# ── BOSS 38: Search ─────────────────────────────────────────────────────
class TestBoss38Search:
    def test_fts(self):
        from engine.chat.search import ChatSearch
        db = MockDB()
        cs = ChatSearch(db)
        mid = os.urandom(16)
        cs.index(mid, "hello world from bridnet", b'\x01'*8)
        results = cs.search("bridnet")
        assert len(results) >= 1

# ── BOSS 42: Export ──────────────────────────────────────────────────────
class TestBoss42Export:
    def test_export_txt(self, tmp_path):
        from engine.social.export import ChatExporter
        db = MockDB()
        peer = os.urandom(8)
        db.execute(
            "INSERT INTO messages(mid,peer,sender,text,ts,flags) VALUES(?,?,?,?,?,?)",
            (os.urandom(16), peer, os.urandom(8), "Test msg", int(time.time()), 0))
        ce = ChatExporter(db)
        out = str(tmp_path / "export.txt")
        ce.export_txt(peer, out)
        with open(out) as f:
            assert "Test msg" in f.read()

# ── BOSS 43: 2FA ────────────────────────────────────────────────────────
class TestBoss43TwoFA:
    def test_totp_secret(self):
        from engine.privacy.auth import TOTP2FA
        db = MockDB()
        t = TOTP2FA(db)
        secret = t.generate_secret()
        assert len(secret) > 10

# ── BOSS 44: PIN Lock ───────────────────────────────────────────────────
class TestBoss44PIN:
    def test_pin_set_verify(self):
        from engine.privacy.auth import PINLock
        db = MockDB()
        pl = PINLock(db)
        pl.set_pin("1234")
        assert pl.verify("1234") == True
        assert pl.verify("0000") == False

    def test_lockout(self):
        from engine.privacy.auth import PINLock
        db = MockDB()
        pl = PINLock(db)
        pl.set_pin("5678")
        for _ in range(3):
            pl.verify("0000")
        with pytest.raises(PermissionError):
            pl.verify("0000")

# ── BOSS 45: Privacy ────────────────────────────────────────────────────
class TestBoss45Privacy:
    def test_settings(self):
        from engine.privacy.auth import PrivacySettings
        db = MockDB()
        ps = PrivacySettings(db)
        ps.set('last_seen', 'nobody')
        assert ps.get('last_seen') == 'nobody'

# ── BOSS 46: Sessions ───────────────────────────────────────────────────
class TestBoss46Sessions:
    def test_session_lifecycle(self):
        from engine.privacy.auth import SessionManager
        db = MockDB()
        sm = SessionManager(db)
        s1 = sm.register("Windows PC", "192.168.1.1")
        s2 = sm.register("Android", "10.0.0.1")
        assert len(sm.list_sessions()) == 2
        sm.kill(s2)
        assert len(sm.list_sessions()) == 1

# ── BOSS 47: Bot Create ─────────────────────────────────────────────────
class TestBoss47BotCreate:
    def test_create_bot(self):
        from engine.bots.api import BotManager
        db = MockDB()
        bm = BotManager(db)
        bot = bm.create_bot("testbot", os.urandom(8))
        assert bot.username == "testbot"
        assert len(bot.token) == 48
        found = bm.get_bot(bot.token)
        assert found.username == "testbot"

# ── BOSS 48: Inline Keyboards ───────────────────────────────────────────
class TestBoss48InlineKB:
    def test_keyboard(self):
        from engine.bots.api import InlineKeyboard
        kb = InlineKeyboard()
        kb.add_row([{"text": "Yes", "callback_data": "yes"},
                     {"text": "No", "callback_data": "no"}])
        j = kb.to_json()
        assert "Yes" in j
        kb2 = InlineKeyboard.from_json(j)
        assert len(kb2.rows) == 1

# ── BOSS 49: Callbacks ──────────────────────────────────────────────────
class TestBoss49Callbacks:
    def test_callback(self):
        from engine.bots.api import BotManager
        db = MockDB()
        bm = BotManager(db)
        bot = bm.create_bot("cb_bot", os.urandom(8))
        update = bm.handle_callback(bot.token, "yes", os.urandom(8), os.urandom(16))
        assert update['data'] == 'yes'

# ── BOSS 50: Long Polling ───────────────────────────────────────────────
class TestBoss50Polling:
    def test_get_updates(self):
        from engine.bots.api import BotManager
        db = MockDB()
        bm = BotManager(db)
        bot = bm.create_bot("poll_bot", os.urandom(8))
        bm.handle_callback(bot.token, "click", os.urandom(8), os.urandom(16))
        updates = bm.get_updates(bot.token)
        assert len(updates) == 1

# ── BOSS 51: Bot Commands ───────────────────────────────────────────────
class TestBoss51Commands:
    def test_commands(self):
        from engine.bots.api import BotManager
        db = MockDB()
        bm = BotManager(db)
        bot = bm.create_bot("cmd_bot", os.urandom(8))
        bm.set_commands(bot.token, [
            {"command": "start", "description": "Start the bot"},
            {"command": "help", "description": "Get help"},
        ])
        cmds = bm.get_commands(bot.token)
        assert len(cmds) == 2

# ── BOSS 52: Activity Detector ──────────────────────────────────────────
class TestBoss52Activity:
    def test_detect(self):
        from engine.social.activity import ActivityDetector
        d = ActivityDetector()
        status = d.detect()
        assert 'status' in status
        assert status['status'] in (1, 2)

# ── BOSS 53: Presence Protocol ──────────────────────────────────────────
class TestBoss53Presence:
    def test_encode_decode(self):
        from engine.social.activity import presence_enc, presence_dec
        data = presence_enc(1, 1, "Playing Minecraft")
        s, a, t, since = presence_dec(data)
        assert s == 1
        assert a == 1
        assert t == "Playing Minecraft"