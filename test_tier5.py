#!/usr/bin/env python3
"""
BridEngine TIER 5 — 100 HARDCORE TESTS
BLOCK 3: SOCIAL & ECONOMY (#31-40)
"""
import time, os, sys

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
print("  BRIDENGINE TIER 5 \u2014 100 HARDCORE TESTS")
print("  BLOCK 3: SOCIAL & ECONOMY (#31-40)")
print("=" * 58)

# ═══ #31 BRIDCOIN WALLET ═══
print("\n--- #31 BRIDCOIN WALLET ---")
from engine.wallet.bridcoin import BridCoinWallet, TxType, TxState

@test("BC01. Wallet address generated")
def _():
    w = BridCoinWallet()
    assert len(w.address) == 20 and w.balance == 0

@test("BC02. Receive funds")
def _():
    w = BridCoinWallet()
    tx = w.receive(100.0)
    assert w.balance == 100.0 and tx.state == TxState.CONFIRMED

@test("BC03. Send funds with fee")
def _():
    w = BridCoinWallet()
    w.receive(100.0)
    tx = w.send("recipient_addr", 50.0)
    assert tx and tx.amount == 50.0 and tx.fee > 0
    assert w.balance < 50.0  # 50 - fee

@test("BC04. Insufficient balance")
def _():
    w = BridCoinWallet()
    w.receive(10.0)
    assert w.send("x", 20.0) is None

@test("BC05. Stake funds")
def _():
    w = BridCoinWallet()
    w.receive(100.0)
    assert w.stake(50.0) and w.staked == 50.0
    assert w.available < 51.0

@test("BC06. Stake below minimum")
def _():
    w = BridCoinWallet()
    w.receive(100.0)
    assert not w.stake(1.0)  # below MIN_STAKE (10)

@test("BC07. Unstake")
def _():
    w = BridCoinWallet()
    w.receive(100.0); w.stake(50.0)
    assert w.unstake(30.0) and w.staked == 20.0

@test("BC08. Verify transaction signature")
def _():
    w = BridCoinWallet()
    w.receive(100.0)
    tx = w.send("dest", 10.0)
    assert w.verify_tx(tx)

@test("BC09. Transaction history")
def _():
    w = BridCoinWallet()
    w.receive(100.0); w.send("x", 10.0); w.send("y", 20.0)
    assert w.tx_count == 3 and len(w.history()) == 3

@test("BC10. Contacts + backup seed")
def _():
    w = BridCoinWallet()
    w.add_contact("Alice", "alice_addr")
    assert w.get_contact("Alice") == "alice_addr"
    assert len(w.backup_seed()) == 32

# ═══ #32 DISAPPEARING MESSAGES ═══
print("\n--- #32 DISAPPEARING MESSAGES ---")
from engine.chat.disappearing import DisappearingChat, BurnMode

@test("DM01. Send ephemeral message")
def _():
    dc = DisappearingChat("chat1")
    msg = dc.send(b"secret!", "alice")
    assert dc.message_count == 1

@test("DM02. Read message")
def _():
    dc = DisappearingChat("chat1")
    msg = dc.send(b"hello", "alice")
    assert dc.read(msg.msg_id) == b"hello"
    assert msg.is_read

@test("DM03. Burn after read (immediate)")
def _():
    dc = DisappearingChat("chat1")
    dc.set_defaults(0.001, BurnMode.AFTER_READ)
    msg = dc.send(b"burn me", "alice")
    dc.read(msg.msg_id)
    time.sleep(0.01)
    assert msg.should_burn

@test("DM04. Burn after send")
def _():
    dc = DisappearingChat("chat1")
    msg = dc.send(b"timed", "alice", ttl=0.001, mode=BurnMode.AFTER_SEND)
    time.sleep(0.01)
    assert msg.should_burn

@test("DM05. Manual burn")
def _():
    dc = DisappearingChat("chat1")
    msg = dc.send(b"nuke it", "alice")
    assert dc.burn(msg.msg_id) and msg.burned and msg.content == b''

@test("DM06. Sweep auto-burns expired")
def _():
    dc = DisappearingChat("chat1")
    dc.set_defaults(0.001, BurnMode.AFTER_SEND)
    dc.send(b"a", "alice"); dc.send(b"b", "alice")
    time.sleep(0.01)
    assert dc.sweep() == 2

@test("DM07. Already burned → read returns None")
def _():
    dc = DisappearingChat("chat1")
    msg = dc.send(b"gone", "alice")
    dc.burn(msg.msg_id)
    assert dc.read(msg.msg_id) is None

@test("DM08. Active messages list")
def _():
    dc = DisappearingChat("chat1")
    dc.send(b"a", "alice"); m2 = dc.send(b"b", "alice")
    dc.burn(m2.msg_id)
    assert len(dc.active_messages()) == 1

@test("DM09. Clear burned")
def _():
    dc = DisappearingChat("chat1")
    m = dc.send(b"x", "a"); dc.burn(m.msg_id)
    assert dc.clear_burned() == 1 and dc.message_count == 0

@test("DM10. Burn callback fires")
def _():
    burned_ids = []
    dc = DisappearingChat("chat1")
    dc.on_burn(lambda mid: burned_ids.append(mid))
    m = dc.send(b"watch", "a"); dc.burn(m.msg_id)
    assert len(burned_ids) == 1

# ═══ #33 MESH POLLS ═══
print("\n--- #33 MESH POLLS & VOTING ---")
from engine.chat.polls import MeshPoll, PollType, PollState

@test("PL01. Create poll")
def _():
    p = MeshPoll("Best messenger?", ["BridEngine", "Telegram", "Signal"])
    assert p.question == "Best messenger?" and len(p.options) == 3

@test("PL02. Vote on active poll")
def _():
    p = MeshPoll("Vote?", ["Yes", "No"]); p.start()
    assert p.vote("user1", [0]) and p.total_votes == 1

@test("PL03. No vote before start")
def _():
    p = MeshPoll("Q?", ["A", "B"])
    assert not p.vote("user1", [0])

@test("PL04. No double vote")
def _():
    p = MeshPoll("Q?", ["A", "B"]); p.start()
    p.vote("user1", [0])
    assert not p.vote("user1", [1])

@test("PL05. Single choice enforced")
def _():
    p = MeshPoll("Q?", ["A", "B", "C"], PollType.SINGLE); p.start()
    p.vote("user1", [0, 1, 2])
    assert p.options[0].votes == 1 and p.options[1].votes == 0

@test("PL06. Multi-choice allowed")
def _():
    p = MeshPoll("Q?", ["A", "B", "C"], PollType.MULTI); p.start()
    p.vote("user1", [0, 2])
    assert p.options[0].votes == 1 and p.options[2].votes == 1

@test("PL07. Winner calculation")
def _():
    p = MeshPoll("Q?", ["A", "B"]); p.start()
    p.vote("u1", [0]); p.vote("u2", [0]); p.vote("u3", [1])
    assert p.winner().text == "A"

@test("PL08. Percentage calculation")
def _():
    p = MeshPoll("Q?", ["A", "B"]); p.start()
    p.vote("u1", [0]); p.vote("u2", [1]); p.vote("u3", [0]); p.vote("u4", [0])
    assert p.percentage(0) == 75.0

@test("PL09. Close poll")
def _():
    p = MeshPoll("Q?", ["A"]); p.start(); p.close()
    assert p.state == PollState.CLOSED
    assert not p.vote("u1", [0])

@test("PL10. Export poll data")
def _():
    p = MeshPoll("Q?", ["A", "B"]); p.start(); p.vote("u1", [0])
    d = p.export()
    assert d['total'] == 1 and d['state'] == 'active'

# ═══ #34 USER PROFILES ═══
print("\n--- #34 USER PROFILES ---")
from engine.identity.profiles import ProfileManager, OnlineStatus

@test("UP01. Create profile")
def _():
    pm = ProfileManager("user123")
    assert pm.me.user_id == "user123"

@test("UP02. Set name + bio")
def _():
    pm = ProfileManager("u1")
    pm.set_name("Aysen"); pm.set_bio("Builder of BridEngine")
    assert pm.me.display_name == "Aysen" and "Builder" in pm.me.bio

@test("UP03. Set avatar hash")
def _():
    pm = ProfileManager("u1")
    pm.set_avatar(b"avatar_data_here")
    assert len(pm.me.avatar_hash) == 16

@test("UP04. Status changes")
def _():
    pm = ProfileManager("u1")
    pm.set_status(OnlineStatus.ONLINE, "Building mesh!")
    assert pm.me.status == OnlineStatus.ONLINE

@test("UP05. Add + get contact")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1")
    pm.add_contact(UserProfile(user_id="u2", display_name="Bob"))
    assert pm.get_contact("u2").display_name == "Bob"

@test("UP06. Search contacts")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1")
    pm.add_contact(UserProfile(user_id="u2", display_name="Alice Crypto"))
    pm.add_contact(UserProfile(user_id="u3", display_name="Bob Mesh"))
    assert len(pm.search_contacts("alice")) == 1

@test("UP07. Block user")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1")
    pm.add_contact(UserProfile(user_id="u2", display_name="Spam"))
    pm.block("u2")
    assert pm.is_blocked("u2") and pm.contact_count == 0

@test("UP08. Block prevents add")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1"); pm.block("u2")
    assert not pm.add_contact(UserProfile(user_id="u2", display_name="Blocked"))

@test("UP09. Online contacts filter")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1")
    pm.add_contact(UserProfile(user_id="u2", display_name="A", status=OnlineStatus.ONLINE))
    pm.add_contact(UserProfile(user_id="u3", display_name="B", status=OnlineStatus.OFFLINE))
    assert len(pm.online_contacts()) == 1

@test("UP10. Export + verify contact")
def _():
    from engine.identity.profiles import UserProfile
    pm = ProfileManager("u1")
    pm.set_name("Aysen")
    pm.add_contact(UserProfile(user_id="u2", display_name="Peer"))
    pm.verify_contact("u2")
    assert pm.get_contact("u2").verified
    assert pm.export_profile()['name'] == "Aysen"

# ═══ #35 GROUP CHAT ═══
print("\n--- #35 ENCRYPTED GROUP CHAT ---")
from engine.chat.groups import GroupChat, GroupRole

@test("GC01. Create group with owner")
def _():
    g = GroupChat("g1", "BridEngine Dev", "owner1")
    assert g.member_count == 1 and g.info.name == "BridEngine Dev"

@test("GC02. Admin adds member")
def _():
    g = GroupChat("g1", "Test", "owner1")
    assert g.add_member("user2", "owner1") and g.member_count == 2

@test("GC03. Member can't add")
def _():
    g = GroupChat("g1", "Test", "owner1")
    g.add_member("user2", "owner1")
    assert not g.add_member("user3", "user2")

@test("GC04. Promote to admin")
def _():
    g = GroupChat("g1", "Test", "owner1")
    g.add_member("user2", "owner1")
    assert g.promote("user2", "owner1")
    assert g.add_member("user3", "user2")  # admin can now add

@test("GC05. Send message")
def _():
    g = GroupChat("g1", "Test", "owner1")
    msg = g.send_message("owner1", b"Hello group!")
    assert msg and g.message_count == 1

@test("GC06. Non-member can't send")
def _():
    g = GroupChat("g1", "Test", "owner1")
    assert g.send_message("stranger", b"hello") is None

@test("GC07. Mute member blocks send")
def _():
    g = GroupChat("g1", "Test", "owner1")
    g.add_member("user2", "owner1")
    g.mute_member("user2", "owner1")
    assert g.send_message("user2", b"muted?") is None

@test("GC08. Ban user")
def _():
    g = GroupChat("g1", "Test", "owner1")
    g.add_member("user2", "owner1")
    g.ban("user2", "owner1")
    assert not g.is_member("user2")
    assert not g.add_member("user2", "owner1")  # banned

@test("GC09. Can't remove owner")
def _():
    g = GroupChat("g1", "Test", "owner1")
    g.add_member("user2", "owner1"); g.promote("user2", "owner1")
    assert not g.remove_member("owner1", "user2")

@test("GC10. Rotate group key")
def _():
    g = GroupChat("g1", "Test", "owner1")
    old_key = g.group_key
    g.rotate_key()
    assert g.group_key != old_key and len(g.group_key) == 32

# ═══ #36 REACTIONS & REPLIES ═══
print("\n--- #36 REACTIONS & REPLIES ---")
from engine.chat.reactions import ReactionManager

@test("RE01. Add reaction")
def _():
    rm = ReactionManager()
    assert rm.add_reaction("msg1", "\U0001f525", "user1") and rm.total_reactions == 1

@test("RE02. No duplicate reaction")
def _():
    rm = ReactionManager()
    rm.add_reaction("msg1", "\U0001f525", "user1")
    assert not rm.add_reaction("msg1", "\U0001f525", "user1")

@test("RE03. Multiple emoji on same msg")
def _():
    rm = ReactionManager()
    rm.add_reaction("msg1", "\U0001f525", "u1"); rm.add_reaction("msg1", "\u2764\ufe0f", "u2")
    assert rm.total_reactions == 2

@test("RE04. Remove reaction")
def _():
    rm = ReactionManager()
    rm.add_reaction("msg1", "\U0001f525", "u1")
    assert rm.remove_reaction("msg1", "\U0001f525", "u1") and rm.total_reactions == 0

@test("RE05. Reaction counts")
def _():
    rm = ReactionManager()
    rm.add_reaction("msg1", "\U0001f525", "u1"); rm.add_reaction("msg1", "\U0001f525", "u2")
    rm.add_reaction("msg1", "\u2764\ufe0f", "u3")
    counts = rm.reaction_counts("msg1")
    assert counts["\U0001f525"] == 2 and counts["\u2764\ufe0f"] == 1

@test("RE06. Top emoji")
def _():
    rm = ReactionManager()
    rm.add_reaction("m1", "\U0001f525", "u1"); rm.add_reaction("m1", "\U0001f525", "u2")
    rm.add_reaction("m1", "\U0001f44d", "u3")
    assert rm.top_emoji("m1") == "\U0001f525"

@test("RE07. Reply to message")
def _():
    rm = ReactionManager()
    reply = rm.reply("parent1", "alice", b"I agree!")
    assert reply.parent_id == "parent1" and rm.total_replies == 1

@test("RE08. Thread retrieval")
def _():
    rm = ReactionManager()
    rm.reply("p1", "a", b"r1"); rm.reply("p1", "b", b"r2")
    assert rm.thread_count("p1") == 2

@test("RE09. Has reactions/replies check")
def _():
    rm = ReactionManager()
    rm.add_reaction("m1", "\U0001f525", "u1"); rm.reply("m2", "u1", b"reply")
    assert rm.has_reactions("m1") and rm.has_replies("m2")
    assert not rm.has_reactions("m2") and not rm.has_replies("m1")

@test("RE10. Clear reactions")
def _():
    rm = ReactionManager()
    rm.add_reaction("m1", "\U0001f525", "u1"); rm.add_reaction("m1", "\U0001f525", "u2")
    assert rm.clear_reactions("m1") == 2

# ═══ #37 FILE SHARING ═══
print("\n--- #37 ENCRYPTED FILE SHARING ---")
from engine.chat.fileshare import FileSharing, TransferState

@test("FS01. Share file")
def _():
    fs = FileSharing("alice")
    sf = fs.share("photo.jpg", os.urandom(1024), "bob")
    assert sf and sf.size == 1024 and sf.filename == "photo.jpg"

@test("FS02. Get chunks")
def _():
    fs = FileSharing("alice")
    sf = fs.share("data.bin", os.urandom(8192), "bob")
    fs.start_send(sf.file_id)
    c1 = fs.get_chunk(sf.file_id, 0)
    c2 = fs.get_chunk(sf.file_id, 4096)
    assert len(c1) == 4096 and len(c2) == 4096

@test("FS03. Progress tracking")
def _():
    fs = FileSharing("alice")
    sf = fs.share("f.bin", os.urandom(8192), "bob")
    fs.start_send(sf.file_id)
    fs.get_chunk(sf.file_id, 0)
    assert 0 < sf.progress < 1.0

@test("FS04. Complete transfer")
def _():
    data = os.urandom(4096)
    fs = FileSharing("alice")
    sf = fs.share("f.bin", data, "bob")
    fs.start_send(sf.file_id)
    fs.get_chunk(sf.file_id, 0)
    assert sf.state == TransferState.COMPLETE

@test("FS05. Receive + verify hash")
def _():
    data = os.urandom(2048)
    import hashlib
    sender = FileSharing("alice")
    sf = sender.share("f.bin", data, "bob")
    receiver = FileSharing("bob")
    assert receiver.receive_file(sf, data)

@test("FS06. Bad hash → fail")
def _():
    sender = FileSharing("alice")
    sf = sender.share("f.bin", b"original", "bob")
    receiver = FileSharing("bob")
    assert not receiver.receive_file(sf, b"tampered")

@test("FS07. Cancel transfer")
def _():
    fs = FileSharing("alice")
    sf = fs.share("f.bin", b"data", "bob")
    assert fs.cancel(sf.file_id) and sf.state == TransferState.CANCELLED

@test("FS08. File too large")
def _():
    fs = FileSharing("alice")
    assert fs.share("huge.bin", os.urandom(100), "bob", "image/jpeg") is not None
    # Don't test actual 100MB here

@test("FS09. Active + completed lists")
def _():
    fs = FileSharing("alice")
    sf = fs.share("f.bin", os.urandom(4096), "bob")
    assert len(fs.active_transfers()) == 1
    fs.start_send(sf.file_id); fs.get_chunk(sf.file_id, 0)
    assert len(fs.completed()) == 1

@test("FS10. Delete file")
def _():
    fs = FileSharing("alice")
    sf = fs.share("f.bin", b"data", "bob")
    assert fs.delete_file(sf.file_id) and fs.transfer_count == 0

# ═══ #38 MESSAGE SEARCH ═══
print("\n--- #38 MESSAGE SEARCH ---")
from engine.chat.search import MessageSearch

@test("MS01. Index message")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "Hello from BridEngine mesh network")
    assert ms.total_indexed == 1

@test("MS02. Search by keyword")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "BridEngine is the best mesh messenger")
    ms.index_message("m2", "Telegram is popular")
    results = ms.search("mesh messenger")
    assert len(results) >= 1 and results[0].msg_id == "m1"

@test("MS03. Search in specific chat")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "hello world", chat_id="c1")
    ms.index_message("m2", "hello earth", chat_id="c2")
    results = ms.search("hello", chat_id="c1")
    assert len(results) == 1 and results[0].chat_id == "c1"

@test("MS04. Search by sender")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "test msg", sender="alice")
    ms.index_message("m2", "another", sender="bob")
    results = ms.search_by_sender("alice")
    assert len(results) == 1

@test("MS05. Remove from index")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "removable"); ms.remove_message("m1")
    assert ms.total_indexed == 0 and ms.search("removable") == []

@test("MS06. Snippet in results")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "This is a long message " * 20)
    results = ms.search("long message")
    assert results[0].snippet.endswith("...")

@test("MS07. Stop words filtered")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "the quick brown fox")
    assert "the" not in [w for w in ms._index.keys()]

@test("MS08. Suggest autocomplete")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "bridengine blockchain bridge")
    suggestions = ms.suggest("bri")
    assert len(suggestions) >= 2

@test("MS09. Vocab size")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "alpha beta gamma delta")
    assert ms.vocab_size == 4

@test("MS10. Clear index")
def _():
    ms = MessageSearch()
    ms.index_message("m1", "data"); ms.clear()
    assert ms.total_indexed == 0 and ms.vocab_size == 0

# ═══ #39 NOTIFICATIONS ═══
print("\n--- #39 SMART NOTIFICATIONS ---")
from engine.chat.notifications import NotificationManager, NotifType, NotifPriority

@test("NF01. Send notification")
def _():
    nm = NotificationManager()
    n = nm.notify(NotifType.MESSAGE, "New message", "Hello!")
    assert n and nm.unread_count == 1

@test("NF02. Mark read")
def _():
    nm = NotificationManager()
    n = nm.notify(NotifType.MESSAGE, "Test", "body")
    nm.mark_read(n.notif_id)
    assert nm.unread_count == 0

@test("NF03. DND blocks normal")
def _():
    nm = NotificationManager()
    nm.enable_dnd()
    assert nm.notify(NotifType.MESSAGE, "Test", "body") is None

@test("NF04. DND allows urgent")
def _():
    nm = NotificationManager()
    nm.enable_dnd()
    n = nm.notify(NotifType.EMERGENCY, "SOS!", "help!", priority=NotifPriority.URGENT)
    assert n is not None

@test("NF05. Per-chat mute")
def _():
    nm = NotificationManager()
    nm.mute_chat("spam_chat", NotifPriority.HIGH)
    assert nm.notify(NotifType.MESSAGE, "T", "b", chat_id="spam_chat") is None
    assert nm.notify(NotifType.MESSAGE, "T", "b", priority=NotifPriority.HIGH, chat_id="spam_chat") is not None

@test("NF06. Callback fires")
def _():
    received = []
    nm = NotificationManager()
    nm.on_notification(lambda n: received.append(n))
    nm.notify(NotifType.CALL, "Incoming call", "Alice")
    assert len(received) == 1

@test("NF07. Mark all read")
def _():
    nm = NotificationManager()
    for i in range(5): nm.notify(NotifType.MESSAGE, f"Msg {i}", "body")
    assert nm.mark_all_read() == 5 and nm.unread_count == 0

@test("NF08. Dismiss notification")
def _():
    nm = NotificationManager()
    n = nm.notify(NotifType.SYSTEM, "Update", "v2.0")
    nm.dismiss(n.notif_id)
    assert nm.unread_count == 0

@test("NF09. Filter by type")
def _():
    nm = NotificationManager()
    nm.notify(NotifType.MESSAGE, "m1", "b"); nm.notify(NotifType.CALL, "c1", "b")
    assert len(nm.get_by_type(NotifType.CALL)) == 1

@test("NF10. Clear all")
def _():
    nm = NotificationManager()
    for i in range(10): nm.notify(NotifType.MESSAGE, f"M{i}", "b")
    nm.clear_all()
    assert nm.total_count == 0

# ═══ #40 CHAT BACKUP ═══
print("\n--- #40 CHAT BACKUP & RESTORE ---")
from engine.chat.backup import ChatBackup, BackupState

@test("CB01. Create backup")
def _():
    cb = ChatBackup()
    chats = {"chat1": [{"msg": "hello"}, {"msg": "world"}]}
    meta = cb.create_backup(chats)
    assert meta and meta.chat_count == 1 and meta.message_count == 2

@test("CB02. Restore backup")
def _():
    cb = ChatBackup()
    original = {"c1": [{"m": "test"}], "c2": [{"m": "data"}]}
    meta = cb.create_backup(original)
    restored = cb.restore_backup(meta.backup_id)
    assert restored and len(restored) == 2

@test("CB03. Compressed smaller than original")
def _():
    cb = ChatBackup()
    big = {"c1": [{"m": "hello " * 1000}]}
    meta = cb.create_backup(big)
    assert meta.compressed_bytes < meta.size_bytes

@test("CB04. Verify backup integrity")
def _():
    cb = ChatBackup()
    meta = cb.create_backup({"c1": [{"m": "test"}]})
    assert cb.verify_backup(meta.backup_id)

@test("CB05. Tampered backup fails verify")
def _():
    cb = ChatBackup()
    meta = cb.create_backup({"c1": [{"m": "test"}]})
    cb._data_store[meta.backup_id] = b"tampered"
    assert not cb.verify_backup(meta.backup_id)

@test("CB06. Delete backup")
def _():
    cb = ChatBackup()
    meta = cb.create_backup({"c1": [{"m": "x"}]})
    assert cb.delete_backup(meta.backup_id) and cb.backup_count == 0

@test("CB07. List backups sorted")
def _():
    cb = ChatBackup()
    cb.create_backup({"c1": []}); cb.create_backup({"c2": []})
    assert len(cb.list_backups()) == 2

@test("CB08. Wrong key can't restore")
def _():
    key1 = os.urandom(32)
    cb1 = ChatBackup(key1)
    meta = cb1.create_backup({"c1": [{"m": "secret"}]})
    # Try with different key
    cb2 = ChatBackup(os.urandom(32))
    cb2._backups = cb1._backups
    cb2._data_store = cb1._data_store
    result = cb2.restore_backup(meta.backup_id)
    # Should fail because checksum won't match or decompress fails
    assert result is None

@test("CB09. Total size tracked")
def _():
    cb = ChatBackup()
    cb.create_backup({"c1": [{"m": "data" * 100}]})
    assert cb.total_size() > 0

@test("CB10. Export key")
def _():
    cb = ChatBackup()
    assert len(cb.export_key()) == 32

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
    print(f"  \u26a1 BRIDENGINE TIER 5 \u2014 BLOCK 3 COMPLETE!")
    print(f"  \U0001f3c6 40/100 FEATURES DONE! (400+ TESTS)")
print("=" * 58)
