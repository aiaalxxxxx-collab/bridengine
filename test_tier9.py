#!/usr/bin/env python3
"""
BridEngine TIER 9 — 100 HARDCORE TESTS
BLOCK 7: SOCIAL & INTERACTIVE (#71-80)
"""
import time, os

t0 = time.time()
P, F, E = 0, 0, []

def test(name):
    def dec(fn):
        global P, F
        try:
            fn(); P += 1; print(f"  \u2705 {name}")
        except Exception as e:
            F += 1; E.append(f"{name}: {e}"); print(f"  \u274c {name}: {e}")
    return dec

print("=" * 58)
print("  BRIDENGINE TIER 9 \u2014 100 HARDCORE TESTS")
print("  BLOCK 7: SOCIAL & INTERACTIVE (#71-80)")
print("=" * 58)

# ═══ #71 MINI APPS PLATFORM ═══
print("\n--- #71 MINI APPS PLATFORM ---")
from engine.social.miniapps import MiniAppPlatform, AppCategory, AppState

@test("MA01. Submit app")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("Snake", "dev1", AppCategory.GAME, "Classic snake game")
    assert app and app.state == AppState.DRAFT

@test("MA02. Publish app")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("Snake", "dev1", AppCategory.GAME)
    assert mp.publish(app.app_id)
    assert app.state == AppState.PUBLISHED

@test("MA03. Install app")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME); mp.publish(app.app_id)
    assert mp.install(app.app_id, "user1")
    assert app.installs == 1

@test("MA04. Can't install unpublished")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME)
    assert not mp.install(app.app_id, "user1")

@test("MA05. Double install blocked")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME); mp.publish(app.app_id)
    mp.install(app.app_id, "user1")
    assert not mp.install(app.app_id, "user1")
    assert app.installs == 1

@test("MA06. Rate app")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME)
    mp.rate(app.app_id, "u1", 5.0); mp.rate(app.app_id, "u2", 3.0)
    assert app.rating == 4.0

@test("MA07. Search by name")
def _():
    mp = MiniAppPlatform()
    a1 = mp.submit("Snake", "dev", AppCategory.GAME); mp.publish(a1.app_id)
    a2 = mp.submit("Chess", "dev", AppCategory.GAME); mp.publish(a2.app_id)
    assert len(mp.search("snake")) == 1

@test("MA08. Search by category")
def _():
    mp = MiniAppPlatform()
    a1 = mp.submit("X", "dev", AppCategory.GAME); mp.publish(a1.app_id)
    a2 = mp.submit("Y", "dev", AppCategory.FINANCE); mp.publish(a2.app_id)
    assert len(mp.search(category=AppCategory.GAME)) == 1

@test("MA09. Uninstall + top apps")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME); mp.publish(app.app_id)
    mp.install(app.app_id, "u1"); mp.install(app.app_id, "u2")
    mp.uninstall(app.app_id, "u1")
    assert len(mp.get_user_apps("u1")) == 0
    assert len(mp.top_apps()) == 1

@test("MA10. Stats + suspend")
def _():
    mp = MiniAppPlatform()
    app = mp.submit("X", "dev", AppCategory.GAME); mp.publish(app.app_id)
    mp.install(app.app_id, "u1")
    mp.suspend(app.app_id)
    assert mp.stats()['apps'] == 1
    assert app.state == AppState.SUSPENDED

# ═══ #72 SPACES (AUDIO ROOMS) ═══
print("\n--- #72 SPACES (AUDIO ROOMS) ---")
from engine.social.spaces import SpacesManager, SpaceState, SpaceRole

@test("SP01. Create space")
def _():
    sm = SpacesManager()
    s = sm.create("Tech Talk", "host1")
    assert s and s.host == "host1"

@test("SP02. Start space")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id)
    assert s.state == SpaceState.LIVE

@test("SP03. Join space")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id)
    assert sm.join(s.space_id, "user1")
    assert len(s.participants) == 2

@test("SP04. Can't join non-live")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h")
    assert not sm.join(s.space_id, "u1")

@test("SP05. Raise hand")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id); sm.join(s.space_id, "u1")
    sm.raise_hand(s.space_id, "u1")
    assert "u1" in sm.get_raised_hands(s.space_id)

@test("SP06. Promote to speaker")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id); sm.join(s.space_id, "u1")
    sm.promote_speaker(s.space_id, "u1")
    assert s.participants["u1"].role == SpaceRole.SPEAKER

@test("SP07. Demote to listener")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id); sm.join(s.space_id, "u1")
    sm.promote_speaker(s.space_id, "u1")
    sm.demote_listener(s.space_id, "u1")
    assert s.participants["u1"].role == SpaceRole.LISTENER

@test("SP08. Max speakers enforced")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h", max_speakers=1); sm.start(s.space_id)
    sm.join(s.space_id, "u1"); sm.join(s.space_id, "u2")
    sm.promote_speaker(s.space_id, "u1")
    assert not sm.promote_speaker(s.space_id, "u2")

@test("SP09. End space")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id)
    sm.end(s.space_id)
    assert s.state == SpaceState.ENDED

@test("SP10. Stats")
def _():
    sm = SpacesManager()
    s = sm.create("T", "h"); sm.start(s.space_id); sm.join(s.space_id, "u1")
    st = sm.stats()
    assert st['live'] == 1 and st['participants'] == 2

# ═══ #73 WATCH TOGETHER ═══
print("\n--- #73 WATCH TOGETHER ---")
from engine.social.watchtogether import WatchTogether, PlaybackState

@test("WT01. Create session")
def _():
    wt = WatchTogether()
    s = wt.create("host1", "https://video.url/123")
    assert s and s.host == "host1"

@test("WT02. Join session")
def _():
    wt = WatchTogether()
    s = wt.create("host", "url"); wt.join(s.session_id, "u1")
    assert wt.viewer_count(s.session_id) == 2

@test("WT03. Play/pause")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.play(s.session_id)
    assert s.state == PlaybackState.PLAYING
    wt.pause(s.session_id)
    assert s.state == PlaybackState.PAUSED

@test("WT04. Seek position")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.seek(s.session_id, 5000)
    assert s.position_ms == 5000

@test("WT05. Chat during watch")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.join(s.session_id, "u1")
    wt.send_chat(s.session_id, "u1", "LOL")
    assert len(wt.get_chat(s.session_id)) == 1

@test("WT06. Non-viewer can't chat")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u")
    assert not wt.send_chat(s.session_id, "stranger", "spam")

@test("WT07. Leave session")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.join(s.session_id, "u1")
    wt.leave(s.session_id, "u1")
    assert wt.viewer_count(s.session_id) == 1

@test("WT08. Host can't leave")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u")
    assert not wt.leave(s.session_id, "h")

@test("WT09. End session")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.play(s.session_id); wt.end(s.session_id)
    assert s.state == PlaybackState.STOPPED

@test("WT10. Stats")
def _():
    wt = WatchTogether()
    s = wt.create("h", "u"); wt.play(s.session_id); wt.join(s.session_id, "u1")
    st = wt.stats()
    assert st['active'] == 1 and st['viewers'] == 2

# ═══ #74 COLLABORATIVE WHITEBOARD ═══
print("\n--- #74 COLLABORATIVE WHITEBOARD ---")
from engine.social.whiteboard import WhiteboardManager, ToolType

@test("WB01. Create board")
def _():
    wm = WhiteboardManager()
    b = wm.create("Design", "alice")
    assert b and "alice" in b.users

@test("WB02. Draw stroke")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "alice")
    stroke = wm.draw(b.board_id, "alice", ToolType.PEN, [(0,0),(100,100)])
    assert stroke and wm.stroke_count(b.board_id) == 1

@test("WB03. Multi-user draw")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "alice"); wm.join(b.board_id, "bob")
    wm.draw(b.board_id, "alice", ToolType.PEN, [(0,0)])
    wm.draw(b.board_id, "bob", ToolType.PEN, [(50,50)])
    assert wm.stroke_count(b.board_id) == 2

@test("WB04. Non-member can't draw")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "alice")
    assert wm.draw(b.board_id, "stranger", ToolType.PEN, [(0,0)]) is None

@test("WB05. Undo stroke")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a")
    wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)])
    wm.draw(b.board_id, "a", ToolType.PEN, [(1,1)])
    wm.undo(b.board_id, "a")
    assert wm.stroke_count(b.board_id) == 1

@test("WB06. Redo stroke")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a")
    wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)])
    wm.undo(b.board_id, "a")
    wm.redo(b.board_id, "a")
    assert wm.stroke_count(b.board_id) == 1

@test("WB07. Layers")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a"); wm.add_layer(b.board_id)
    wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)], layer=0)
    wm.draw(b.board_id, "a", ToolType.PEN, [(1,1)], layer=1)
    assert len(wm.get_strokes(b.board_id, layer=0)) == 1

@test("WB08. Clear board")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a")
    wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)])
    wm.clear(b.board_id)
    assert wm.stroke_count(b.board_id) == 0

@test("WB09. Color + width")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a")
    s = wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)], color="#FF0000", width=5.0)
    assert s.color == "#FF0000" and s.width == 5.0

@test("WB10. Stats")
def _():
    wm = WhiteboardManager()
    b = wm.create("B", "a")
    wm.draw(b.board_id, "a", ToolType.PEN, [(0,0)])
    st = wm.stats()
    assert st['boards'] == 1 and st['strokes'] == 1

# ═══ #75 SCREEN SHARE ═══
print("\n--- #75 SCREEN SHARE ---")
from engine.social.screenshare import ScreenShareManager, ShareMode, ShareState

@test("SS01. Start sharing")
def _():
    sm = ScreenShareManager()
    s = sm.start("user1", ShareMode.FULLSCREEN)
    assert s and s.state == ShareState.ACTIVE

@test("SS02. Add viewer")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.add_viewer(s.session_id, "u2")
    assert sm.viewer_count(s.session_id) == 1

@test("SS03. Pause/resume")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.pause(s.session_id)
    assert s.state == ShareState.PAUSED
    sm.resume(s.session_id)
    assert s.state == ShareState.ACTIVE

@test("SS04. Stop sharing")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.stop(s.session_id)
    assert s.state == ShareState.STOPPED

@test("SS05. Can't add viewer to stopped")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.stop(s.session_id)
    assert not sm.add_viewer(s.session_id, "u2")

@test("SS06. Annotations")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.add_viewer(s.session_id, "u2")
    sm.annotate(s.session_id, "u2", {"type": "arrow", "x": 100, "y": 200})
    assert len(s.annotations) == 1

@test("SS07. Frame counter")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1")
    for _ in range(10): sm.send_frame(s.session_id)
    assert s.frames_sent == 10

@test("SS08. Region mode")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1", ShareMode.REGION)
    assert s.mode == ShareMode.REGION

@test("SS09. Remove viewer")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.add_viewer(s.session_id, "u2")
    sm.remove_viewer(s.session_id, "u2")
    assert sm.viewer_count(s.session_id) == 0

@test("SS10. Stats")
def _():
    sm = ScreenShareManager()
    s = sm.start("u1"); sm.send_frame(s.session_id)
    st = sm.stats()
    assert st['active'] == 1 and st['frames'] == 1

# ═══ #76 INTERACTIVE POLLS 2.0 ═══
print("\n--- #76 INTERACTIVE POLLS 2.0 ---")
from engine.social.polls2 import PollsManager, PollType

@test("PL01. Create poll")
def _():
    pm = PollsManager()
    p = pm.create("alice", "Best lang?", ["Python", "Rust", "Go"])
    assert p and len(p.options) == 3

@test("PL02. Vote")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A", "B"])
    assert pm.vote(p.poll_id, "u1", ["opt_0"])
    assert pm.voter_count(p.poll_id) == 1

@test("PL03. No double vote")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A", "B"])
    pm.vote(p.poll_id, "u1", ["opt_0"])
    assert not pm.vote(p.poll_id, "u1", ["opt_1"])

@test("PL04. Results with percentages")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A", "B"])
    pm.vote(p.poll_id, "u1", ["opt_0"]); pm.vote(p.poll_id, "u2", ["opt_0"])
    pm.vote(p.poll_id, "u3", ["opt_1"])
    r = pm.get_results(p.poll_id)
    assert r['total_votes'] == 3 and r['results'][0]['pct'] > 60

@test("PL05. Quiz mode")
def _():
    pm = PollsManager()
    p = pm.create("a", "2+2?", ["3", "4", "5"], PollType.QUIZ, correct_idx=1)
    pm.vote(p.poll_id, "u1", ["opt_1"])
    assert pm.get_quiz_score(p.poll_id, "u1") == True

@test("PL06. Wrong quiz answer")
def _():
    pm = PollsManager()
    p = pm.create("a", "2+2?", ["3", "4"], PollType.QUIZ, correct_idx=1)
    pm.vote(p.poll_id, "u1", ["opt_0"])
    assert pm.get_quiz_score(p.poll_id, "u1") == False

@test("PL07. Anonymous poll")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A"], anonymous=True)
    assert pm.is_anonymous(p.poll_id)

@test("PL08. Close poll")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A", "B"])
    pm.close(p.poll_id)
    assert not pm.vote(p.poll_id, "u1", ["opt_0"])

@test("PL09. Invalid option rejected")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A"])
    assert not pm.vote(p.poll_id, "u1", ["opt_99"])

@test("PL10. Stats")
def _():
    pm = PollsManager()
    p = pm.create("a", "Q?", ["A", "B"])
    pm.vote(p.poll_id, "u1", ["opt_0"])
    st = pm.stats()
    assert st['polls'] == 1 and st['total_votes'] == 1

# ═══ #77 ENCRYPTED STORIES ═══
print("\n--- #77 ENCRYPTED STORIES ---")
from engine.social.stories import StoriesManager, StoryType

@test("ST01. Post story")
def _():
    sm = StoriesManager()
    s = sm.post("alice", StoryType.TEXT, "Hello world!")
    assert s and s.encrypted

@test("ST02. View story")
def _():
    sm = StoriesManager()
    s = sm.post("alice", StoryType.IMAGE, "photo.jpg")
    sm.view(s.story_id, "bob")
    assert "bob" in sm.get_viewers(s.story_id)

@test("ST03. React to story")
def _():
    sm = StoriesManager()
    s = sm.post("alice", StoryType.TEXT, "Hi")
    sm.react(s.story_id, "bob", "\U0001f525")
    assert s.reactions["bob"] == "\U0001f525"

@test("ST04. Get user stories")
def _():
    sm = StoriesManager()
    sm.post("alice", StoryType.TEXT, "A"); sm.post("alice", StoryType.TEXT, "B")
    assert len(sm.get_user_stories("alice")) == 2

@test("ST05. Delete story")
def _():
    sm = StoriesManager()
    s = sm.post("alice", StoryType.TEXT, "X")
    sm.delete(s.story_id, "alice")
    assert len(sm.get_user_stories("alice")) == 0

@test("ST06. Expired stories filtered")
def _():
    sm = StoriesManager(ttl_hours=0.0001)
    s = sm.post("alice", StoryType.TEXT, "X")
    s.expires = time.time() - 1
    assert len(sm.get_user_stories("alice")) == 0

@test("ST07. Feed from contacts")
def _():
    sm = StoriesManager()
    sm.post("alice", StoryType.TEXT, "A"); sm.post("bob", StoryType.TEXT, "B")
    feed = sm.get_feed(["alice", "bob"])
    assert len(feed) == 2

@test("ST08. Cleanup expired")
def _():
    sm = StoriesManager()
    s = sm.post("alice", StoryType.TEXT, "X"); s.expires = time.time() - 1
    removed = sm.cleanup_expired()
    assert removed == 1

@test("ST09. Story types")
def _():
    sm = StoriesManager()
    s1 = sm.post("a", StoryType.TEXT, "t")
    s2 = sm.post("a", StoryType.IMAGE, "i")
    s3 = sm.post("a", StoryType.VIDEO, "v")
    assert s1.story_type == StoryType.TEXT and s3.story_type == StoryType.VIDEO

@test("ST10. Stats")
def _():
    sm = StoriesManager()
    sm.post("a", StoryType.TEXT, "X"); sm.post("b", StoryType.TEXT, "Y")
    st = sm.stats()
    assert st['active'] == 2 and st['total_created'] == 2

# ═══ #78 THREADS (FORUM MODE) ═══
print("\n--- #78 THREADS (FORUM MODE) ---")
from engine.social.threads import ThreadsManager

@test("TH01. Create thread")
def _():
    tm = ThreadsManager()
    t = tm.create("Bug Report", "alice", "group1", "Found a bug")
    assert t and len(t.posts) == 1

@test("TH02. Reply to thread")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1", "OP")
    r = tm.reply(t.thread_id, "bob", "I agree")
    assert r and tm.post_count(t.thread_id) == 2

@test("TH03. Can't reply to locked")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1"); tm.lock(t.thread_id)
    assert tm.reply(t.thread_id, "bob", "X") is None

@test("TH04. Upvote post")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1", "OP")
    pid = t.posts[0].post_id
    assert tm.vote(t.thread_id, pid, "bob", True)
    assert t.posts[0].upvotes == 1

@test("TH05. No double vote")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1", "OP"); pid = t.posts[0].post_id
    tm.vote(t.thread_id, pid, "bob", True)
    assert not tm.vote(t.thread_id, pid, "bob", False)

@test("TH06. Pin thread")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1"); tm.pin(t.thread_id)
    assert t.pinned

@test("TH07. Group threads sorted")
def _():
    tm = ThreadsManager()
    t1 = tm.create("T1", "a", "g1"); t2 = tm.create("T2", "a", "g1")
    tm.pin(t1.thread_id)
    threads = tm.get_group_threads("g1")
    assert threads[0].pinned

@test("TH08. Search threads")
def _():
    tm = ThreadsManager()
    tm.create("Python Help", "a", "g1", "Need help with Python")
    tm.create("Rust Tips", "a", "g1", "Rust is fast")
    assert len(tm.search("python")) == 1

@test("TH09. Tags")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1", tags=["bug", "urgent"])
    assert "bug" in t.tags

@test("TH10. Stats")
def _():
    tm = ThreadsManager()
    t = tm.create("T", "a", "g1", "OP"); tm.reply(t.thread_id, "b", "R")
    st = tm.stats()
    assert st['threads'] == 1 and st['posts'] == 2

# ═══ #79 SCHEDULED MESSAGES ═══
print("\n--- #79 SCHEDULED MESSAGES ---")
from engine.social.scheduled import ScheduleManager, ScheduleState, RecurType

@test("SM01. Schedule message")
def _():
    sm = ScheduleManager()
    m = sm.schedule("alice", "chat1", "Hello!", time.time() + 3600)
    assert m and m.state == ScheduleState.PENDING

@test("SM02. Process due messages")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "Now!", time.time() - 1)
    due = sm.process_due()
    assert len(due) == 1 and due[0].state == ScheduleState.SENT

@test("SM03. Future not processed")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "Later", time.time() + 99999)
    due = sm.process_due()
    assert len(due) == 0

@test("SM04. Cancel message")
def _():
    sm = ScheduleManager()
    m = sm.schedule("a", "c1", "X", time.time() + 3600)
    assert sm.cancel(m.msg_id)
    assert m.state == ScheduleState.CANCELLED

@test("SM05. Edit message")
def _():
    sm = ScheduleManager()
    m = sm.schedule("a", "c1", "Old", time.time() + 3600)
    sm.edit(m.msg_id, text="New")
    assert m.text == "New"

@test("SM06. Can't edit sent")
def _():
    sm = ScheduleManager()
    m = sm.schedule("a", "c1", "X", time.time() - 1)
    sm.process_due()
    assert not sm.edit(m.msg_id, text="Y")

@test("SM07. Recurring daily")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "Daily!", time.time() - 1, recur=RecurType.DAILY)
    due = sm.process_due()
    assert len(due) == 1
    assert sm.pending_count == 1

@test("SM08. Get pending")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "X", time.time() + 100)
    sm.schedule("a", "c1", "Y", time.time() + 200)
    assert len(sm.get_pending("a")) == 2

@test("SM09. Get sent history")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "X", time.time() - 1)
    sm.process_due()
    assert len(sm.get_sent()) == 1

@test("SM10. Stats")
def _():
    sm = ScheduleManager()
    sm.schedule("a", "c1", "X", time.time() + 100)
    sm.schedule("a", "c1", "Y", time.time() - 1); sm.process_due()
    st = sm.stats()
    assert st['pending'] == 1 and st['sent'] == 1

# ═══ #80 ACHIEVEMENTS & XP ═══
print("\n--- #80 ACHIEVEMENTS & XP ---")
from engine.social.achievements import AchievementSystem, BadgeRarity

@test("AX01. Earn XP")
def _():
    ax = AchievementSystem()
    xp = ax.add_xp("u1", "message_sent")
    assert xp == 1 and ax.get_xp("u1") == 1

@test("AX02. Level up")
def _():
    ax = AchievementSystem()
    for _ in range(150): ax.add_xp("u1", "message_sent")
    assert ax.get_level("u1") == 2

@test("AX03. Create badge")
def _():
    ax = AchievementSystem()
    b = ax.add_badge("Early Bird", "First 100 users", BadgeRarity.RARE)
    assert b and b.rarity == BadgeRarity.RARE

@test("AX04. Award badge")
def _():
    ax = AchievementSystem()
    b = ax.add_badge("Pioneer", "desc", BadgeRarity.LEGENDARY)
    assert ax.award_badge("u1", b.badge_id)
    assert len(ax.get_badges("u1")) == 1

@test("AX05. No double badge")
def _():
    ax = AchievementSystem()
    b = ax.add_badge("X", "d", BadgeRarity.COMMON)
    ax.award_badge("u1", b.badge_id)
    assert not ax.award_badge("u1", b.badge_id)

@test("AX06. Streak tracking")
def _():
    ax = AchievementSystem()
    ax.update_streak("u1"); ax.update_streak("u1")
    p = ax.get_or_create("u1")
    assert p.streak_days == 2

@test("AX07. Different XP actions")
def _():
    ax = AchievementSystem()
    ax.add_xp("u1", "message_sent")
    ax.add_xp("u1", "call_made")
    ax.add_xp("u1", "bounty_completed")
    assert ax.get_xp("u1") == 56

@test("AX08. Leaderboard")
def _():
    ax = AchievementSystem()
    for _ in range(50): ax.add_xp("alice", "message_sent")
    for _ in range(10): ax.add_xp("bob", "message_sent")
    lb = ax.leaderboard()
    assert lb[0].user_id == "alice"

@test("AX09. Custom XP rules")
def _():
    ax = AchievementSystem()
    ax.set_xp_rule("custom_action", 100)
    ax.add_xp("u1", "custom_action")
    assert ax.get_xp("u1") == 100

@test("AX10. Stats")
def _():
    ax = AchievementSystem()
    ax.add_xp("u1", "message_sent"); ax.add_xp("u2", "call_made")
    ax.add_badge("X", "d", BadgeRarity.COMMON)
    st = ax.stats()
    assert st['users'] == 2 and st['badges'] == 1

# ═══ REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 58)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E: print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/100 TESTS PASSED in {dt:.2f}s")
    print(f"  \u26a1 BRIDENGINE TIER 9 \u2014 BLOCK 7 COMPLETE!")
    print(f"  \U0001f3ae 80/100 FEATURES! SOCIAL BEAST! (800+ TESTS)")
print("=" * 58)
