"""
BridEngine v1.0 — Full Integration Test Suite
Tests REAL APIs (not guessed names)
"""
import time, tempfile, os

t = time.time()
passed = 0
failed = 0
errors = []

def test(name):
    global passed, failed
    def decorator(fn):
        global passed, failed
        try:
            fn()
            passed += 1
            print(f"  OK  {name}")
        except Exception as e:
            failed += 1
            errors.append(f"{name}: {e}")
            print(f"  ERR {name}: {e}")
    return decorator


# ══════════════════════════════════════════
# 1. CORE IMPORTS
# ══════════════════════════════════════════
@test("1. Core imports (15 modules)")
def _():
    from engine.kernel.event_loop import EventBus
    from engine.net.protocol import BlockProtoV2
    from engine.crypto.signal import X3DH, DoubleRatchet
    from engine.data.storage import StorageEngine
    from engine.data.cache import CacheLayer
    from engine.data.files import FileEngine
    from engine.data.sync import SyncEngine
    from engine.media.audio import AudioPipeline
    import engine.media.video
    from engine.web.htmlparser import HTMLParser
    from engine.web.cssparser import CSSParser
    from engine.web.jsengine import JSEngine
    from engine.ai.ollama import OllamaClient
    from engine.ai.whisper import WhisperSTT
    from engine.ai.botruntime import BridFather


# ══════════════════════════════════════════
# 2. PROTOCOL ROUNDTRIP
# ══════════════════════════════════════════
@test("2. BlockProtoV2 encode/decode")
def _():
    from engine.net.protocol import BlockProtoV2
    msg = BlockProtoV2.encode(1, b'Hello BridNet!')
    typ, payload = BlockProtoV2.decode(msg)
    assert typ == 1
    assert payload == b'Hello BridNet!'


# ══════════════════════════════════════════
# 3. EVENTBUS SYNC
# ══════════════════════════════════════════
@test("3. EventBus pub/sub (emit_sync)")
def _():
    from engine.kernel.event_loop import EventBus
    bus = EventBus()
    received = []
    bus.on('message', lambda d: received.append(d))
    bus.emit_sync('message', {'text': 'test'})
    bus.emit_sync('message', {'text': 'test2'})
    assert len(received) == 2
    assert received[0]['text'] == 'test'


# ══════════════════════════════════════════
# 4. X3DH KEY EXCHANGE
# ══════════════════════════════════════════
@test("4. X3DH handshake (Alice -> Bob)")
def _():
    from engine.crypto.signal import X3DH
    alice = X3DH()
    bob = X3DH()
    bob_bundle = bob.bundle()
    result = alice.initiate(bob_bundle)
    alice_sk = result[-1]
    # respond also returns tuple
    bob_result = bob.respond(result[1])
    bob_sk = bob_result if isinstance(bob_result, bytes) else bob_result[-1]
    assert alice_sk == bob_sk
    assert len(alice_sk) >= 32


# ══════════════════════════════════════════
# 5. DOUBLE RATCHET
# ══════════════════════════════════════════
@test("5. DoubleRatchet encrypt/decrypt")
def _():
    from engine.crypto.signal import X3DH, DoubleRatchet
    alice_x = X3DH()
    bob_x = X3DH()
    bob_bundle = bob_x.bundle()
    result = alice_x.initiate(bob_bundle)
    sk = result[-1]
    bob_result = bob_x.respond(result[1])
    bob_sk = bob_result if isinstance(bob_result, bytes) else bob_result[-1]
    # Create ratchets with shared secret
    alice_r = DoubleRatchet.init_alice(sk, bob_x.spk_pub, alice_x.ik_pub, bob_x.ik_pub)
    bob_r = DoubleRatchet.init_bob(bob_sk, (bob_x.spk, bob_x.spk_pub), bob_x.ik_pub, alice_x.ik_pub)
    ct = alice_r.encrypt(b'Privet iz Yakutska!')
    pt = bob_r.decrypt(ct)
    assert pt == b'Privet iz Yakutska!'


# ══════════════════════════════════════════
# 6. STORAGE ENGINE
# ══════════════════════════════════════════
@test("6. StorageEngine save/get")
def _():
    from engine.data.storage import StorageEngine
    tmp = tempfile.mkdtemp()
    db = StorageEngine(data_dir=tmp)
    db.open()
    db.save_chat('chat1', 'private', 'Test Chat', 'alice')
    chats = db.get_chats()
    assert len(chats) >= 1
    db.close()


# ══════════════════════════════════════════
# 7. CACHE LAYER
# ══════════════════════════════════════════
@test("7. CacheLayer set/get")
def _():
    from engine.data.cache import CacheLayer
    tmp = tempfile.mkdtemp()
    cache = CacheLayer(cache_dir=tmp, mem_maxsize=100)
    cache.set('key1', 'value1')
    assert cache.get('key1') == 'value1'
    assert cache.get('nonexistent') is None


# ══════════════════════════════════════════
# 8. FILE ENGINE
# ══════════════════════════════════════════
@test("8. FileEngine store/retrieve")
def _():
    from engine.data.files import FileEngine
    tmp = tempfile.mkdtemp()
    fe = FileEngine(data_dir=tmp)
    data = b'BridNet test file content'
    fid, nonce = fe.store_file(data)
    retrieved = fe.retrieve_file(fid)
    assert retrieved == data


# ══════════════════════════════════════════
# 9. BRIDENGINE LIFECYCLE
# ══════════════════════════════════════════
@test("9. BridEngine init/stop lifecycle")
def _():
    from engine import BridEngine
    e = BridEngine()
    e.init()
    assert e.module_count >= 2
    assert e.service_count >= 2
    e.stop()
    assert e.module_count == 0


# ══════════════════════════════════════════
# 10. SDL2 RENDERER
# ══════════════════════════════════════════
@test("10. SDL2 renderer import")
def _():
    import engine.render.sdl2_renderer


# ══════════════════════════════════════════
dt = time.time() - t
print()
print("=" * 50)
total = passed + failed
print(f"  RESULTS: {passed}/{total} passed in {dt:.2f}s")
if errors:
    print(f"  FAILED ({failed}):")
    for e in errors:
        print(f"    - {e}")
else:
    print(f"  ALL TESTS PASSED!")
print("=" * 50)
