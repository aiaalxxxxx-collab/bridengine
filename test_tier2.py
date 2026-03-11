#!/usr/bin/env python3
"""
BridEngine TIER 2 — 70 HARDCORE TESTS
Features #4,5,6,7,9,17,18
Run: python test_tier2.py
"""
import time, os, sys, tempfile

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
print("  BRIDENGINE TIER 2 \u2014 70 HARDCORE TESTS")
print("=" * 58)

# ═══════════ #4 TRIPWIRE MESSAGES ═══════════
print("\n--- #4 TRIPWIRE MESSAGES ---")

from engine.privacy.tripwire import TripwireMessage, TripwireAlert

@test("TW01. Create tripwire message")
def _():
    tw = TripwireMessage(os.urandom(32))
    msg = tw.create("Top secret info")
    assert msg['id'] and len(msg['id']) == 32
    assert msg['text'] == "Top secret info"
    assert msg['canary'] and len(msg['canary']) == 16

@test("TW02. Screenshot trigger fires alert")
def _():
    tw = TripwireMessage(os.urandom(32))
    tw.create("Secret", track_screenshot=True)
    alert = tw.trigger("screenshot", os.urandom(32), {"device": "Android"})
    assert alert is not None
    assert alert.trigger_type == "screenshot"
    assert alert.metadata['device'] == "Android"

@test("TW03. Forward trigger fires alert")
def _():
    tw = TripwireMessage(os.urandom(32))
    tw.create("Secret", track_forward=True)
    alert = tw.trigger("forward", os.urandom(32))
    assert alert is not None
    assert alert.trigger_type == "forward"

@test("TW04. Copy trigger fires alert")
def _():
    tw = TripwireMessage(os.urandom(32))
    tw.create("Secret", track_copy=True)
    alert = tw.trigger("copy", os.urandom(32))
    assert alert is not None

@test("TW05. Disabled tracking \u2192 no alert")
def _():
    tw = TripwireMessage(os.urandom(32))
    tw.create("Secret", track_screenshot=False, track_forward=False, track_copy=False)
    assert tw.trigger("screenshot", os.urandom(32)) is None

@test("TW06. Self-destruct on trigger")
def _():
    tw = TripwireMessage(os.urandom(32))
    msg = tw.create("Destroy me", self_destruct_on_trigger=True)
    tw.trigger("screenshot", os.urandom(32))
    assert msg['text'] == "[DESTROYED - Tripwire triggered]"

@test("TW07. Integrity verification")
def _():
    tw = TripwireMessage(os.urandom(32))
    msg = tw.create("Original text")
    assert tw.verify_integrity(msg['id'], "Original text")
    assert not tw.verify_integrity(msg['id'], "Tampered text")

@test("TW08. Canary token verification")
def _():
    sender = os.urandom(32)
    tw = TripwireMessage(sender)
    msg = tw.create("Test")
    assert tw.verify_canary(msg['id'], msg['canary'])
    assert not tw.verify_canary(msg['id'], "fake_token_1234")

@test("TW09. Alert callback fires")
def _():
    alerts = []
    tw = TripwireMessage(os.urandom(32))
    tw.set_alert_callback(lambda a: alerts.append(a))
    tw.create("Watch me")
    tw.trigger("screenshot", os.urandom(32))
    assert len(alerts) == 1

@test("TW10. Max views limit")
def _():
    tw = TripwireMessage(os.urandom(32))
    msg = tw.create("Limited", max_views=3)
    assert tw.record_view(msg['id'])  # view 1
    assert tw.record_view(msg['id'])  # view 2
    assert not tw.record_view(msg['id'])  # view 3 = limit


# ═══════════ #5 BURN AFTER READING 2.0 ═══════════
print("\n--- #5 BURN AFTER READING 2.0 ---")

from engine.chat.burn import BurnAfterReading, BurnMessage

@test("BR01. Create burn message")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("This will self destruct", wpm=200)
    assert not msg.burned
    assert len(msg.words) == 4

@test("BR02. Start reading shows first chunk")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("one two three four five six seven eight nine ten", reveal_window=3)
    visible = burn.start_reading(msg.msg_id)
    assert visible == "one two three"

@test("BR03. Force burn destroys immediately")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("Secret message here")
    burn.force_burn(msg.msg_id)
    assert burn.is_burned(msg.msg_id)
    assert msg.text == ""
    assert msg.words == []

@test("BR04. Burned message returns None")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("Gone")
    burn.force_burn(msg.msg_id)
    assert burn.tick(msg.msg_id) is None

@test("BR05. Reading advances position")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("a b c d e f g h i j", wpm=60000, reveal_window=3)
    burn.start_reading(msg.msg_id)
    time.sleep(0.05)
    visible = burn.tick(msg.msg_id)
    # Should have advanced
    assert visible is not None or msg.burned

@test("BR06. Active count tracks unburned")
def _():
    burn = BurnAfterReading(os.urandom(32))
    burn.create("msg1"); burn.create("msg2"); m3 = burn.create("msg3")
    assert burn.active_count == 3
    burn.force_burn(m3.msg_id)
    assert burn.active_count == 2

@test("BR07. Non-existent message returns None")
def _():
    burn = BurnAfterReading(os.urandom(32))
    assert burn.start_reading("nonexistent") is None
    assert burn.tick("nonexistent") is None

@test("BR08. Reveal window respected")
def _():
    burn = BurnAfterReading(os.urandom(32))
    msg = burn.create("a b c d e f g h", reveal_window=2)
    visible = burn.start_reading(msg.msg_id)
    assert len(visible.split()) == 2

@test("BR09. Force burn returns False for unknown")
def _():
    burn = BurnAfterReading(os.urandom(32))
    assert not burn.force_burn("no_such_id")

@test("BR10. Already burned \u2192 is_burned True")
def _():
    burn = BurnAfterReading(os.urandom(32))
    assert burn.is_burned("never_existed")


# ═══════════ #6 GHOST MODE ═══════════
print("\n--- #6 GHOST MODE ---")

from engine.privacy.ghost import GhostMode, GhostLevel, GhostConfig

@test("GH01. Default is OFF")
def _():
    g = GhostMode()
    assert g.level == GhostLevel.OFF
    assert not g.is_active

@test("GH02. Enable FULL blocks everything")
def _():
    g = GhostMode()
    g.enable(GhostLevel.FULL)
    assert g.is_active
    assert not g.should_send_typing()
    assert not g.should_send_read_receipt()
    assert not g.should_send_online()
    assert not g.should_send_delivery()

@test("GH03. PARTIAL blocks typing + read only")
def _():
    g = GhostMode()
    g.enable(GhostLevel.PARTIAL)
    assert not g.should_send_typing()
    assert not g.should_send_read_receipt()
    assert g.should_send_online()   # still visible

@test("GH04. PARANOID enables delay")
def _():
    g = GhostMode()
    g.enable(GhostLevel.PARANOID)
    assert g.should_delay_message()
    delay = g.get_delay_seconds()
    assert 60 <= delay <= 1800

@test("GH05. Per-contact ghost")
def _():
    g = GhostMode()
    enemy = os.urandom(32)
    friend = os.urandom(32)
    g.enable_for_contact(enemy, GhostLevel.FULL)
    assert not g.should_send_typing(enemy)
    assert g.should_send_typing(friend)  # friend unaffected

@test("GH06. Disable resets everything")
def _():
    g = GhostMode()
    g.enable(GhostLevel.FULL)
    g.disable()
    assert g.level == GhostLevel.OFF
    assert g.should_send_typing()
    assert g.should_send_read_receipt()

@test("GH07. Per-contact override wins over global")
def _():
    g = GhostMode()
    g.enable(GhostLevel.PARTIAL)
    vip = os.urandom(32)
    g.enable_for_contact(vip, GhostLevel.PARANOID)
    assert g.should_delay_message(vip)
    assert not g.should_delay_message()  # global is only PARTIAL

@test("GH08. Fake last seen")
def _():
    g = GhostMode()
    g.enable(GhostLevel.FULL)
    assert g.get_fake_last_seen() is None  # hidden
    g._config.fake_last_seen = 1000000.0
    assert g.get_fake_last_seen() == 1000000.0

@test("GH09. State save/load roundtrip")
def _():
    g = GhostMode()
    g.enable(GhostLevel.FULL)
    p = os.urandom(32)
    g.enable_for_contact(p, GhostLevel.PARANOID)
    d = g.state_dict()
    g2 = GhostMode()
    g2.load_state(d)
    assert g2.level == GhostLevel.FULL
    assert not g2.should_send_typing(p)

@test("GH10. Disable per-contact")
def _():
    g = GhostMode()
    p = os.urandom(32)
    g.enable_for_contact(p, GhostLevel.FULL)
    assert not g.should_send_typing(p)
    g.disable_for_contact(p)
    assert g.should_send_typing(p)


# ═══════════ #7 STEGANOGRAPHY ═══════════
print("\n--- #7 STEGANOGRAPHY ENGINE ---")

from engine.crypto.stego import Stego

@test("ST01. Embed and extract secret")
def _():
    key = os.urandom(32)
    stego = Stego(key)
    # Create fake BMP-like image (header + pixels)
    img = os.urandom(54) + os.urandom(10000)  # 54 byte header + pixel data
    secret = b"Hidden message from Yakutsk"
    result = stego.embed(img, secret)
    assert result is not None
    assert len(result) == len(img)
    extracted = stego.extract(result)
    assert extracted == secret

@test("ST02. Image too small \u2192 None")
def _():
    stego = Stego()
    tiny = os.urandom(60)  # barely any pixel data
    big_secret = b"x" * 1000
    assert stego.embed(tiny, big_secret) is None

@test("ST03. Password-protected stego")
def _():
    stego = Stego()
    img = os.urandom(54) + os.urandom(5000)
    secret = b"Password protected"
    result = stego.embed(img, secret, password="qwerty")
    assert result is not None
    extracted = stego.extract(result, password="qwerty")
    assert extracted == secret

@test("ST04. Wrong password \u2192 garbage")
def _():
    stego = Stego()
    img = os.urandom(54) + os.urandom(5000)
    secret = b"Correct password only"
    result = stego.embed(img, secret, password="correct")
    extracted = stego.extract(result, password="wrong")
    assert extracted != secret

@test("ST05. Detect hidden data")
def _():
    stego = Stego()
    img = os.urandom(54) + os.urandom(5000)
    assert not Stego.detect(img)  # clean image
    result = stego.embed(img, b"test")
    assert Stego.detect(result)  # has hidden data

@test("ST06. Capacity calculation")
def _():
    stego = Stego()
    cap = stego.capacity(10054)  # 54 header + 10000 pixels
    assert cap > 0
    assert cap == 10000 // 8 - 7  # (pixels / 8) - header

@test("ST07. Empty image \u2192 no extract")
def _():
    stego = Stego()
    assert stego.extract(b"") is None
    assert stego.extract(os.urandom(30)) is None

@test("ST08. Large message embed/extract")
def _():
    stego = Stego()
    img = os.urandom(54) + os.urandom(100000)
    secret = os.urandom(5000)
    result = stego.embed(img, secret)
    assert result is not None
    assert stego.extract(result) == secret

@test("ST09. Different keys \u2192 different output")
def _():
    img = os.urandom(54) + os.urandom(5000)
    s1 = Stego(b"key1" + b"\x00" * 28)
    s2 = Stego(b"key2" + b"\x00" * 28)
    r1 = s1.embed(img, b"same secret")
    r2 = s2.embed(img, b"same secret")
    assert r1 != r2

@test("ST10. Image unchanged outside embedded area")
def _():
    stego = Stego()
    img = os.urandom(54) + os.urandom(10000)
    result = stego.embed(img, b"tiny")
    # Header should be identical
    assert result[:54] == img[:54]


# ═══════════ #9 ANTI-FORENSICS WIPE ═══════════
print("\n--- #9 ANTI-FORENSICS WIPE ---")

from engine.privacy.forensics import AntiForensics, WipeStandard

@test("AF01. Secure delete single file")
def _():
    tmp = tempfile.mkdtemp()
    fp = os.path.join(tmp, "secret.txt")
    with open(fp, 'w') as f: f.write("TOP SECRET DATA" * 100)
    af = AntiForensics()
    assert af.secure_delete(fp, WipeStandard.DOD_3)
    assert not os.path.exists(fp)
    assert len(af.wiped_files) == 1

@test("AF02. DOD 7-pass wipe")
def _():
    tmp = tempfile.mkdtemp()
    fp = os.path.join(tmp, "critical.db")
    with open(fp, 'wb') as f: f.write(os.urandom(1024))
    passes = []
    af = AntiForensics(on_progress=lambda f, p, t: passes.append(p))
    af.secure_delete(fp, WipeStandard.DOD_7)
    assert len(passes) == 7
    assert not os.path.exists(fp)

@test("AF03. Wipe directory recursively")
def _():
    tmp = tempfile.mkdtemp()
    for i in range(5):
        with open(os.path.join(tmp, f"file{i}.txt"), 'w') as f:
            f.write(f"data {i}")
    sub = os.path.join(tmp, "subdir")
    os.makedirs(sub)
    with open(os.path.join(sub, "nested.db"), 'w') as f:
        f.write("nested")
    af = AntiForensics()
    count = af.wipe_directory(tmp, WipeStandard.QUICK)
    assert count == 6

@test("AF04. Non-existent file \u2192 False")
def _():
    af = AntiForensics()
    assert not af.secure_delete("/no/such/file.txt")

@test("AF05. Empty file deletion")
def _():
    tmp = tempfile.mkdtemp()
    fp = os.path.join(tmp, "empty.txt")
    open(fp, 'w').close()
    af = AntiForensics()
    assert af.secure_delete(fp)
    assert not os.path.exists(fp)

@test("AF06. Total bytes tracked")
def _():
    tmp = tempfile.mkdtemp()
    fp = os.path.join(tmp, "track.bin")
    with open(fp, 'wb') as f: f.write(os.urandom(4096))
    af = AntiForensics()
    af.secure_delete(fp)
    assert af.total_bytes_wiped == 4096

@test("AF07. QUICK = 1 pass")
def _():
    tmp = tempfile.mkdtemp()
    fp = os.path.join(tmp, "q.bin")
    with open(fp, 'wb') as f: f.write(b"x" * 100)
    passes = []
    af = AntiForensics(on_progress=lambda f, p, t: passes.append(p))
    af.secure_delete(fp, WipeStandard.QUICK)
    assert len(passes) == 1

@test("AF08. Wipe string in memory")
def _():
    af = AntiForensics()
    result = af.secure_wipe_string("password123")
    assert result == b"\x00" * 11

@test("AF09. Non-existent dir \u2192 0 files")
def _():
    af = AntiForensics()
    assert af.wipe_directory("/no/such/dir") == 0

@test("AF10. Multiple files tracked")
def _():
    tmp = tempfile.mkdtemp()
    for i in range(3):
        with open(os.path.join(tmp, f"f{i}.txt"), 'w') as f: f.write("x")
    af = AntiForensics()
    af.wipe_directory(tmp)
    assert len(af.wiped_files) == 3


# ═══════════ #17 EPHEMERAL IDENTITY ═══════════
print("\n--- #17 EPHEMERAL IDENTITY ---")

from engine.identity.ephemeral import EphemeralIdentity

@test("EP01. Create ephemeral identity")
def _():
    eph = EphemeralIdentity.create(ttl_hours=1)
    assert eph.is_alive
    assert len(eph.public_key) == 32
    assert eph.time_remaining > 3500

@test("EP02. Sign and verify")
def _():
    eph = EphemeralIdentity.create()
    sig = eph.sign(b"hello world")
    assert len(sig) == 32
    assert eph.verify(b"hello world", sig)
    assert not eph.verify(b"tampered", sig)

@test("EP03. Auto-destroy on TTL expire")
def _():
    eph = EphemeralIdentity.create(ttl_hours=0.0001)
    time.sleep(0.5)
    assert not eph.is_alive
    assert eph.is_destroyed

@test("EP04. Manual destroy")
def _():
    eph = EphemeralIdentity.create()
    eph.destroy()
    assert eph.is_destroyed
    assert not eph.is_alive
    try:
        eph.public_key
        assert False, "Should raise"
    except RuntimeError:
        pass

@test("EP05. Sign after destroy \u2192 error")
def _():
    eph = EphemeralIdentity.create()
    eph.destroy()
    try:
        eph.sign(b"data")
        assert False
    except RuntimeError:
        pass

@test("EP06. Message count limit")
def _():
    eph = EphemeralIdentity.create(max_messages=3)
    eph.sign(b"1"); eph.sign(b"2"); eph.sign(b"3")
    assert not eph.is_alive  # max reached

@test("EP07. Message count tracked")
def _():
    eph = EphemeralIdentity.create()
    eph.sign(b"a"); eph.sign(b"b")
    assert eph.message_count == 2

@test("EP08. Extend TTL")
def _():
    eph = EphemeralIdentity.create(ttl_hours=0.001)
    eph.extend(hours=10)
    assert eph.time_remaining > 35000

@test("EP09. Different identities = different keys")
def _():
    e1 = EphemeralIdentity.create()
    e2 = EphemeralIdentity.create()
    assert e1.public_key != e2.public_key

@test("EP10. Repr shows status")
def _():
    eph = EphemeralIdentity.create()
    assert "left" in repr(eph)
    eph.destroy()
    assert "DEAD" in repr(eph)


# ═══════════ #18 TAMPER-EVIDENT LOG ═══════════
print("\n--- #18 TAMPER-EVIDENT LOG (Merkle) ---")

from engine.safety.merkle import TamperLog, MerkleEntry

@test("ML01. Create empty log")
def _():
    log = TamperLog()
    assert log.length == 0
    assert log.verify_chain()

@test("ML02. Append and verify")
def _():
    log = TamperLog()
    log.append("login", {"user": "Aysen"})
    log.append("message_sent", {"to": "Bob"})
    assert log.length == 2
    assert log.verify_chain()

@test("ML03. Detect tampering")
def _():
    log = TamperLog()
    log.append("action1"); log.append("action2"); log.append("action3")
    assert log.verify_chain()
    # TAMPER: modify entry
    log._entries[1].data = {"hacked": True}
    assert not log.verify_chain()

@test("ML04. Hash chain links correctly")
def _():
    log = TamperLog()
    e1 = log.append("first")
    e2 = log.append("second")
    assert e2.prev_hash == e1.entry_hash

@test("ML05. Genesis hash is zeros")
def _():
    log = TamperLog()
    e = log.append("first")
    assert e.prev_hash == "0" * 64

@test("ML06. detect_tamper returns index")
def _():
    log = TamperLog()
    for i in range(10):
        log.append(f"action_{i}")
    assert log.detect_tamper() is None
    log._entries[5].data = {"bad": True}
    assert log.detect_tamper() == 5

@test("ML07. Export/load roundtrip")
def _():
    log = TamperLog()
    for i in range(5):
        log.append(f"a{i}", {"i": i})
    exported = log.export()
    log2 = TamperLog()
    log2.load(exported)
    assert log2.length == 5
    assert log2.verify_chain()
    assert log2.root_hash == log.root_hash

@test("ML08. Verify single entry")
def _():
    log = TamperLog()
    log.append("a"); log.append("b"); log.append("c")
    assert log.verify_entry(0)
    assert log.verify_entry(1)
    assert log.verify_entry(2)
    assert not log.verify_entry(99)

@test("ML09. Get proof path")
def _():
    log = TamperLog()
    for i in range(5):
        log.append(f"entry_{i}")
    proof = log.get_proof(3)
    assert proof is not None
    assert len(proof) == 4  # entries 0..3

@test("ML10. 1000 entries stress test")
def _():
    log = TamperLog()
    for i in range(1000):
        log.append("stress", {"n": i})
    assert log.length == 1000
    assert log.verify_chain()


# ═══════════ REPORT ═══════════
dt = time.time() - t0
total = P + F
print()
print("=" * 58)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E:
        print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/70 TESTS PASSED in {dt:.2f}s")
    print(f"  \u26a1 BRIDENGINE TIER 2 \u2014 VERIFIED!")
print("=" * 58)
