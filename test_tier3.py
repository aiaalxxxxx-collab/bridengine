#!/usr/bin/env python3
"""
BridEngine TIER 3 — 100 HARDCORE TESTS
Features #8,10,11,12,13,14,15,16,19,20
"""
import time, os, sys, tempfile, math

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
print("  BRIDENGINE TIER 3 \u2014 100 HARDCORE TESTS")
print("=" * 58)

# ═══ #8 PLAUSIBLE DENIABILITY ═══
print("\n--- #8 PLAUSIBLE DENIABILITY STORAGE ---")
from engine.privacy.deniable import DeniableVolume

@test("PD01. Initialize dual volume")
def _():
    vol = DeniableVolume(size=4096)
    assert vol.initialize("real_pass", "decoy_pass")

@test("PD02. Same password rejected")
def _():
    vol = DeniableVolume()
    assert not vol.initialize("same", "same")

@test("PD03. Unlock real layer")
def _():
    vol = DeniableVolume()
    vol.initialize("alpha", "beta")
    assert vol.unlock("alpha") == "real"
    assert vol.active_layer == "real"

@test("PD04. Unlock decoy layer")
def _():
    vol = DeniableVolume()
    vol.initialize("alpha", "beta")
    assert vol.unlock("beta") == "decoy"

@test("PD05. Wrong password denied")
def _():
    vol = DeniableVolume()
    vol.initialize("a", "b")
    assert vol.unlock("wrong") == "denied"

@test("PD06. Write/read in real layer")
def _():
    vol = DeniableVolume(size=4096)
    vol.initialize("r", "d")
    vol.unlock("r")
    assert vol.write("secret.txt", b"TOP SECRET")
    assert vol.read("secret.txt") == b"TOP SECRET"

@test("PD07. Decoy layer is separate")
def _():
    vol = DeniableVolume(size=4096)
    vol.initialize("r", "d")
    vol.unlock("r")
    vol.write("real.txt", b"REAL DATA")
    vol.lock()
    vol.unlock("d")
    assert vol.read("real.txt") is None
    vol.write("decoy.txt", b"FAKE")
    assert vol.read("decoy.txt") == b"FAKE"

@test("PD08. Volume full \u2192 write fails")
def _():
    vol = DeniableVolume(size=100)
    vol.initialize("r", "d")
    vol.unlock("r")
    assert not vol.write("big.bin", b"x" * 200)

@test("PD09. Delete file + secure wipe")
def _():
    vol = DeniableVolume(size=4096)
    vol.initialize("r", "d")
    vol.unlock("r")
    vol.write("temp.txt", b"delete me")
    assert vol.delete("temp.txt")
    assert vol.read("temp.txt") is None

@test("PD10. List files per layer")
def _():
    vol = DeniableVolume(size=8192)
    vol.initialize("r", "d")
    vol.unlock("r")
    vol.write("a.txt", b"1"); vol.write("b.txt", b"2")
    assert len(vol.list_files()) == 2
    vol.lock()
    vol.unlock("d")
    assert len(vol.list_files()) == 0

# ═══ #10 DECOY TRAFFIC ═══
print("\n--- #10 DECOY TRAFFIC GENERATOR ---")
from engine.net.decoy import DecoyTrafficGenerator, DecoyPattern

@test("DT01. Generate constant packet")
def _():
    gen = DecoyTrafficGenerator(pattern=DecoyPattern.CONSTANT)
    gen.start()
    pkt = gen.tick()
    assert pkt is not None and pkt.is_decoy

@test("DT02. Random pattern varies size")
def _():
    gen = DecoyTrafficGenerator(pattern=DecoyPattern.RANDOM)
    gen.set_size_range(64, 512)
    gen.start()
    sizes = set()
    for _ in range(20): sizes.add(gen.tick().size)
    assert len(sizes) > 1

@test("DT03. Mimic pattern uses real sizes")
def _():
    gen = DecoyTrafficGenerator(pattern=DecoyPattern.MIMIC)
    gen.start()
    gen.record_real_size(200); gen.record_real_size(200)
    pkt = gen.tick()
    assert 150 < pkt.size < 250

@test("DT04. Packet count tracked")
def _():
    gen = DecoyTrafficGenerator()
    gen.start()
    for _ in range(10): gen.tick()
    assert gen.packets_sent == 10

@test("DT05. Bytes tracked")
def _():
    gen = DecoyTrafficGenerator()
    gen.start(); gen.tick()
    assert gen.bytes_sent > 0

@test("DT06. Stop prevents generation")
def _():
    gen = DecoyTrafficGenerator()
    gen.start(); gen.stop()
    assert gen.tick() is None

@test("DT07. Detect decoy packet")
def _():
    gen = DecoyTrafficGenerator()
    gen.start()
    assert gen.is_decoy(gen.tick().payload)

@test("DT08. Real packet not detected")
def _():
    gen = DecoyTrafficGenerator()
    assert not gen.is_decoy(b"normal data here")

@test("DT09. Callback fires")
def _():
    packets = []
    gen = DecoyTrafficGenerator()
    gen.on_packet(lambda p: packets.append(p))
    gen.start(); gen.tick()
    assert len(packets) == 1

@test("DT10. Reset stats")
def _():
    gen = DecoyTrafficGenerator()
    gen.start()
    for _ in range(5): gen.tick()
    gen.reset_stats()
    assert gen.packets_sent == 0 and gen.bytes_sent == 0

# ═══ #11 SCREEN SHIELD ═══
print("\n--- #11 SCREEN CAPTURE PROTECTION ---")
from engine.privacy.screenshield import ScreenShield, ShieldLevel, ShieldEvent

@test("SS01. Default is OFF")
def _():
    s = ScreenShield()
    assert not s.is_active

@test("SS02. BASIC enables FLAG_SECURE")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.BASIC)
    assert s.should_flag_secure()
    assert not s.should_watermark()

@test("SS03. ENHANCED adds watermark")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.ENHANCED)
    s.set_watermark("@Aysen")
    assert s.should_watermark() and s.watermark == "@Aysen"

@test("SS04. PARANOID blocks overlays")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.PARANOID)
    assert s.should_block_overlay() and s.should_blur_on_switch()

@test("SS05. Per-chat level")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.BASIC)
    s.set_chat_level("secret_chat", ShieldLevel.PARANOID)
    assert s.get_chat_level("secret_chat") == ShieldLevel.PARANOID
    assert s.get_chat_level("normal_chat") == ShieldLevel.BASIC

@test("SS06. Report event + callback")
def _():
    alerts = []
    s = ScreenShield()
    s.on_alert(lambda a: alerts.append(a))
    s.report_event(ShieldEvent.SCREENSHOT_BLOCKED)
    assert len(alerts) == 1 and s.blocked_count == 1

@test("SS07. Get policy dict")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.PARANOID)
    p = s.get_policy()
    assert p['flag_secure'] and p['block_overlay']

@test("SS08. Disable resets")
def _():
    s = ScreenShield()
    s.enable(ShieldLevel.PARANOID); s.disable()
    assert not s.is_active and not s.should_flag_secure()

@test("SS09. Clear alerts")
def _():
    s = ScreenShield()
    s.report_event(ShieldEvent.RECORDING_BLOCKED)
    s.clear_alerts()
    assert s.blocked_count == 0

@test("SS10. Multiple events tracked")
def _():
    s = ScreenShield()
    s.report_event(ShieldEvent.SCREENSHOT_BLOCKED)
    s.report_event(ShieldEvent.CAST_BLOCKED)
    s.report_event(ShieldEvent.OVERLAY_DETECTED)
    assert len(s.get_alerts()) == 3

# ═══ #12 PANIC WIPE ═══
print("\n--- #12 PANIC WIPE GESTURE ---")
from engine.safety.gesture import PanicWipe, PanicConfig, GestureType, WipeScope

@test("PW01. Default armed")
def _():
    pw = PanicWipe()
    assert pw.is_armed and not pw.was_triggered

@test("PW02. Five shakes triggers wipe")
def _():
    pw = PanicWipe(PanicConfig(threshold=5, window_seconds=5.0))
    for _ in range(5): pw.feed_accelerometer(30.0, 30.0, 30.0)
    assert pw.was_triggered

@test("PW03. Weak shakes don't trigger")
def _():
    pw = PanicWipe()
    for _ in range(10): pw.feed_accelerometer(1.0, 1.0, 1.0)
    assert not pw.was_triggered

@test("PW04. Disarm prevents trigger")
def _():
    pw = PanicWipe(); pw.disarm()
    for _ in range(10): pw.feed_accelerometer(50.0, 50.0, 50.0)
    assert not pw.was_triggered

@test("PW05. Force trigger works")
def _():
    pw = PanicWipe()
    assert pw.force_trigger() and pw.was_triggered

@test("PW06. Wipe callback fires")
def _():
    scopes = []
    pw = PanicWipe()
    pw.on_wipe(lambda s: scopes.extend(s))
    pw.force_trigger()
    assert WipeScope.FULL in scopes

@test("PW07. Custom scopes")
def _():
    cfg = PanicConfig(scopes=[WipeScope.KEYS, WipeScope.MESSAGES])
    pw = PanicWipe(cfg); pw.force_trigger()
    assert WipeScope.KEYS in pw.wiped_scopes
    assert WipeScope.WALLET not in pw.wiped_scopes

@test("PW08. Shake count in window")
def _():
    pw = PanicWipe(PanicConfig(threshold=10, window_seconds=5.0))
    for _ in range(3): pw.feed_accelerometer(30.0, 30.0, 30.0)
    assert pw.shake_count == 3

@test("PW09. Decoy after wipe")
def _():
    pw = PanicWipe(PanicConfig(decoy_after_wipe=True))
    pw.force_trigger()
    assert pw.should_show_decoy()

@test("PW10. Wipe log recorded")
def _():
    pw = PanicWipe(); pw.force_trigger()
    assert len(pw.wipe_log) == 1 and pw.wipe_log[0]['gesture'] == 'shake'

# ═══ #13 LOCATION SPOOFER ═══
print("\n--- #13 LOCATION SPOOFER ---")
from engine.privacy.spoofer import LocationSpoofer, SpoofMode, GeoPoint

@test("LS01. Set static position")
def _():
    sp = LocationSpoofer()
    sp.set_position(62.0355, 129.6755)
    assert sp.position.lat == 62.0355

@test("LS02. Set city preset")
def _():
    sp = LocationSpoofer()
    assert sp.set_city("yakutsk")
    assert abs(sp.position.lat - 62.0355) < 0.01

@test("LS03. Random walk moves")
def _():
    sp = LocationSpoofer(mode=SpoofMode.RANDOM_WALK)
    sp.set_position(55.0, 37.0); sp.set_speed(100.0); sp.start()
    p1 = sp.tick(); time.sleep(0.05); p2 = sp.tick()
    assert p1.lat != p2.lat or p1.lon != p2.lon

@test("LS04. Route mode follows waypoints")
def _():
    sp = LocationSpoofer()
    sp.set_route([(55.0, 37.0), (55.1, 37.1), (55.2, 37.2)])
    sp.start()
    sp.tick(); sp.tick(); p3 = sp.tick()
    assert abs(p3.lat - 55.2) < 0.001

@test("LS05. Circle mode orbits")
def _():
    sp = LocationSpoofer()
    sp.set_circle(GeoPoint(55.0, 37.0), radius=100)
    sp.set_speed(50.0); sp.start()
    p1 = sp.tick(); time.sleep(0.05); p2 = sp.tick()
    assert p1.lat != p2.lat

@test("LS06. Distance calculation")
def _():
    a = GeoPoint(55.7558, 37.6173); b = GeoPoint(62.0355, 129.6755)
    assert 4000000 < a.distance_to(b) < 6000000

@test("LS07. History tracked")
def _():
    sp = LocationSpoofer()
    sp.set_position(1.0, 1.0); sp.start()
    for _ in range(5): sp.tick()
    assert len(sp.get_history()) >= 5

@test("LS08. Inactive \u2192 no tick")
def _():
    sp = LocationSpoofer(); sp.set_position(1.0, 1.0)
    assert sp.tick() is None

@test("LS09. Available cities")
def _():
    sp = LocationSpoofer()
    assert 'yakutsk' in sp.available_cities()

@test("LS10. Invalid city \u2192 False")
def _():
    assert not LocationSpoofer().set_city("atlantis")

# ═══ #14 WARRANT CANARY ═══
print("\n--- #14 WARRANT CANARY PAGE ---")
from engine.safety.warrant import WarrantCanary

@test("WC01. Publish canary")
def _():
    wc = WarrantCanary()
    stmt = wc.publish()
    assert "NOT received" in stmt.text and stmt.signature

@test("WC02. Verify signature")
def _():
    wc = WarrantCanary()
    stmt = wc.publish()
    assert wc.verify(stmt)

@test("WC03. Revoke canary")
def _():
    wc = WarrantCanary(); wc.publish()
    assert wc.is_alive
    wc.revoke()
    assert not wc.is_alive

@test("WC04. Revoked \u2192 publish fails")
def _():
    wc = WarrantCanary(); wc.revoke()
    try: wc.publish(); assert False
    except RuntimeError: pass

@test("WC05. Revoked \u2192 verify fails")
def _():
    wc = WarrantCanary()
    stmt = wc.publish(); wc.revoke()
    assert not wc.verify(stmt)

@test("WC06. Export page")
def _():
    wc = WarrantCanary(); wc.publish()
    assert wc.export_page()['status'] == 'ACTIVE'

@test("WC07. Revoked \u2192 export None")
def _():
    wc = WarrantCanary(); wc.publish(); wc.revoke()
    assert wc.export_page() is None

@test("WC08. Sequence increments")
def _():
    wc = WarrantCanary()
    s1 = wc.publish(); s2 = wc.publish()
    assert s2.sequence == s1.sequence + 1

@test("WC09. Custom fields")
def _():
    wc = WarrantCanary()
    wc.set_field("jurisdiction", "Russia"); wc.publish()
    assert wc.export_page()['custom']['jurisdiction'] == "Russia"

@test("WC10. History tracks all")
def _():
    wc = WarrantCanary()
    for _ in range(5): wc.publish()
    assert len(wc.history()) == 5

# ═══ #15 KEY CEREMONY ═══
print("\n--- #15 KEY CEREMONY ---")
from engine.crypto.ceremony import KeyCeremony, CeremonyChannel, CeremonyState

@test("KC01. Generate QR payload")
def _():
    kc = KeyCeremony(os.urandom(32))
    payload = kc.generate_qr_payload()
    assert len(payload) == 48 and kc.state == CeremonyState.QR_SHOWN

@test("KC02. Scan QR payload")
def _():
    alice = KeyCeremony(os.urandom(32)); bob = KeyCeremony(os.urandom(32))
    assert bob.scan_qr_payload(alice.generate_qr_payload())

@test("KC03. Full QR + ultrasonic ceremony")
def _():
    ka, kb = os.urandom(32), os.urandom(32)
    alice, bob = KeyCeremony(ka), KeyCeremony(kb)
    qr_a, qr_b = alice.generate_qr_payload(), bob.generate_qr_payload()
    alice.scan_qr_payload(qr_b); bob.scan_qr_payload(qr_a)
    tone_a, tone_b = alice.generate_ultrasonic_payload(), bob.generate_ultrasonic_payload()
    assert bob.verify_ultrasonic_payload(tone_a)
    assert alice.verify_ultrasonic_payload(tone_b)
    assert alice.complete().success and bob.complete().success

@test("KC04. Bad QR rejected")
def _():
    kc = KeyCeremony(os.urandom(32))
    assert not kc.scan_qr_payload(b"short")

@test("KC05. Manual fingerprint verify")
def _():
    alice, bob = KeyCeremony(os.urandom(32)), KeyCeremony(os.urandom(32))
    alice.scan_qr_payload(bob.generate_qr_payload())
    assert alice.verify_manual(bob.fingerprint)

@test("KC06. Channels counted")
def _():
    alice, bob = KeyCeremony(os.urandom(32)), KeyCeremony(os.urandom(32))
    alice.scan_qr_payload(bob.generate_qr_payload())
    assert alice.channels_verified == 1

@test("KC07. Reset clears state")
def _():
    kc = KeyCeremony(os.urandom(32))
    kc.generate_qr_payload(); kc.reset()
    assert kc.state == CeremonyState.INIT

@test("KC08. Fingerprint format")
def _():
    kc = KeyCeremony(os.urandom(32))
    assert len(kc.fingerprint) == 16 and kc.fingerprint == kc.fingerprint.upper()

@test("KC09. No ultrasonic without QR")
def _():
    assert KeyCeremony(os.urandom(32)).generate_ultrasonic_payload() == b''

@test("KC10. Wrong ultrasonic fails")
def _():
    alice, bob = KeyCeremony(os.urandom(32)), KeyCeremony(os.urandom(32))
    alice.scan_qr_payload(bob.generate_qr_payload())
    assert not alice.verify_ultrasonic_payload(os.urandom(16))

# ═══ #16 SPLIT-KEY AUTH ═══
print("\n--- #16 SPLIT-KEY AUTH ---")
from engine.identity.splitkey import SplitKeyAuth, KeyShare

@test("SK01. Generate 3 shares")
def _():
    assert len(SplitKeyAuth(2, 3).generate()) == 3

@test("SK02. Auth with 2 shares")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    assert sk.authenticate([shares[0], shares[1]]) and sk.is_verified

@test("SK03. Auth with 1 share fails")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    assert not sk.authenticate([shares[0]])

@test("SK04. Wrong share rejected")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    fake = KeyShare(index=0, data=os.urandom(32), label="fake")
    assert not sk.authenticate([fake, shares[1]])

@test("SK05. Labels assigned")
def _():
    sk = SplitKeyAuth(2, 3); sk.generate()
    assert 'phone' in sk.share_labels()

@test("SK06. Verify individual share")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    assert sk.verify_share(shares[0])
    assert not sk.verify_share(KeyShare(0, os.urandom(32), "x"))

@test("SK07. Revoke share")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    assert sk.revoke_share(0)
    assert not sk.verify_share(shares[0])

@test("SK08. Lock after max attempts")
def _():
    sk = SplitKeyAuth(2, 3); sk.generate(); sk._max_attempts = 3
    fake = KeyShare(0, os.urandom(32), "bad")
    for _ in range(3): sk.authenticate([fake, fake])
    assert sk.is_locked

@test("SK09. Reset clears verification")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    sk.authenticate([shares[0], shares[1]]); sk.reset()
    assert not sk.is_verified

@test("SK10. Any 2-of-3 combination works")
def _():
    sk = SplitKeyAuth(2, 3); shares = sk.generate()
    assert sk.authenticate([shares[0], shares[2]])
    sk.reset()
    assert sk.authenticate([shares[1], shares[2]])

# ═══ #19 AIR-GAP BRIDGE ═══
print("\n--- #19 AIR-GAP BRIDGE ---")
from engine.net.airgap import AirGapBridge, AirGapConfig, AirGapState

@test("AG01. Encode packet")
def _():
    ag = AirGapBridge()
    pkt = ag.encode_for_send(b"Hello Yakutsk!")
    assert pkt and pkt.payload == b"Hello Yakutsk!"

@test("AG02. Encode + decode roundtrip")
def _():
    ag = AirGapBridge()
    ag.encode_for_send(b"Secret mesh data")
    received = ag.receive_data(ag.get_pending()[0])
    assert received and received.payload == b"Secret mesh data"

@test("AG03. Payload too large \u2192 None")
def _():
    ag = AirGapBridge(AirGapConfig(max_payload=32))
    assert ag.encode_for_send(b"x" * 100) is None

@test("AG04. Checksum mismatch \u2192 error")
def _():
    ag = AirGapBridge()
    ag.encode_for_send(b"test")
    raw = bytearray(ag.get_pending()[0])
    raw[-1] ^= 0xFF
    assert ag.receive_data(bytes(raw)) is None and ag.error_count == 1

@test("AG05. No preamble \u2192 error")
def _():
    assert AirGapBridge().receive_data(b"random garbage") is None

@test("AG06. Tone generation")
def _():
    ag = AirGapBridge()
    tones = ag.generate_tones(b"\x55")
    assert len(tones) == 8

@test("AG07. Transfer time estimate")
def _():
    assert AirGapBridge().estimate_transfer_time(100) > 0

@test("AG08. Bitrate calculation")
def _():
    assert AirGapBridge().bitrate == 20.0

@test("AG09. Packets tracked")
def _():
    ag = AirGapBridge()
    ag.encode_for_send(b"a"); ag.encode_for_send(b"b")
    assert ag.packets_sent == 2

@test("AG10. ECC corrects errors")
def _():
    ag = AirGapBridge(AirGapConfig(error_correction=True))
    ag.encode_for_send(b"ECC test data")
    raw = bytearray(ag.get_pending()[0])
    ecc_start = len(ag.config.preamble) + 2
    raw[ecc_start + 1] ^= 0xFF
    received = ag.receive_data(bytes(raw))
    assert received and received.payload == b"ECC test data"

# ═══ #20 HARDWARE KEY ═══
print("\n--- #20 HARDWARE KEY SUPPORT ---")
from engine.identity.hwkey import HardwareKeyManager, HWKeyType, HWKeyState
import hmac as hmac_mod, hashlib

@test("HK01. Register key")
def _():
    hk = HardwareKeyManager()
    assert hk.register_key("yubi_1", HWKeyType.YUBIKEY, os.urandom(32))
    assert hk.registered_count == 1

@test("HK02. Duplicate register \u2192 False")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.FIDO2, os.urandom(32))
    assert not hk.register_key("k1", HWKeyType.FIDO2, os.urandom(32))

@test("HK03. Connect registered key")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.NFC, os.urandom(32))
    assert hk.connect("k1") and hk.state == HWKeyState.CONNECTED

@test("HK04. Connect unregistered \u2192 False")
def _():
    assert not HardwareKeyManager().connect("unknown")

@test("HK05. Challenge-response auth")
def _():
    hk = HardwareKeyManager()
    pk = os.urandom(32)
    hk.register_key("k1", HWKeyType.YUBIKEY, pk); hk.connect("k1")
    ch = hk.create_challenge("k1")
    response = hmac_mod.new(pk, ch.challenge, hashlib.sha256).digest()
    assert hk.verify_response("k1", response) and hk.state == HWKeyState.AUTHENTICATED

@test("HK06. Wrong response rejected")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.FIDO2, os.urandom(32))
    hk.connect("k1"); hk.create_challenge("k1")
    assert not hk.verify_response("k1", os.urandom(32))

@test("HK07. Lock after failures")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.NFC, os.urandom(32))
    hk.connect("k1"); hk._max_failures = 3
    for _ in range(3):
        hk.create_challenge("k1"); hk.verify_response("k1", os.urandom(32))
    assert hk.is_locked

@test("HK08. TOTP generation")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.TOTP, os.urandom(32))
    code = hk.generate_totp("k1", os.urandom(20))
    assert code and len(code) == 6 and code.isdigit()

@test("HK09. TOTP verification")
def _():
    hk = HardwareKeyManager()
    hk.register_key("k1", HWKeyType.TOTP, os.urandom(32))
    secret = os.urandom(20)
    assert hk.verify_totp("k1", secret, hk.generate_totp("k1", secret))

@test("HK10. Unregister + list")
def _():
    hk = HardwareKeyManager()
    hk.register_key("a", HWKeyType.YUBIKEY, os.urandom(32))
    hk.register_key("b", HWKeyType.NFC, os.urandom(32))
    assert len(hk.list_keys()) == 2
    hk.unregister_key("a")
    assert hk.list_keys() == ["b"]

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
    print(f"  \u26a1 BRIDENGINE TIER 3 \u2014 BLOCK 1 COMPLETE!")
print("=" * 58)
