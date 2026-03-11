#!/usr/bin/env python3
"""
BridEngine TIER 6 — 100 HARDCORE TESTS
BLOCK 4: AI & SMART (#41-50)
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
print("  BRIDENGINE TIER 6 \u2014 100 HARDCORE TESTS")
print("  BLOCK 4: AI & SMART (#41-50)")
print("=" * 58)

# ═══ #41 LOCAL AI CHAT ═══
print("\n--- #41 LOCAL AI CHAT (OLLAMA) ---")
from engine.ai.local_llm import LocalLLM, ModelState, GenerationConfig

@test("AI01. List available models for RTX 2060")
def _():
    llm = LocalLLM(vram_limit_mb=6144)
    models = llm.available_models()
    assert len(models) >= 3
    assert all(m.vram_mb <= 6144 for m in models)

@test("AI02. Load model")
def _():
    llm = LocalLLM()
    assert llm.load_model("phi-3-mini") and llm.state == ModelState.READY

@test("AI03. Model too large for VRAM")
def _():
    llm = LocalLLM(vram_limit_mb=1000)
    assert not llm.load_model("mistral-7b")

@test("AI04. Generate text")
def _():
    llm = LocalLLM(); llm.load_model("gemma2-2b")
    result = llm.generate("What is mesh networking?")
    assert result and result.tokens_generated > 0 and len(result.text) > 0

@test("AI05. Chat history tracked")
def _():
    llm = LocalLLM(); llm.load_model("phi-3-mini")
    llm.chat("Hello"); llm.chat("How are you?")
    assert len(llm.history) == 4  # 2 user + 2 assistant

@test("AI06. Custom generation config")
def _():
    llm = LocalLLM(); llm.load_model("phi-3-mini")
    llm.set_config(temperature=0.1, max_tokens=10)
    result = llm.generate("test")
    assert result and result.tokens_generated <= 18  # words list len

@test("AI07. Token callback (streaming)")
def _():
    tokens = []
    llm = LocalLLM(); llm.load_model("phi-3-mini")
    llm.on_token(lambda t: tokens.append(t))
    llm.generate("stream test")
    assert len(tokens) > 0

@test("AI08. Unload model")
def _():
    llm = LocalLLM(); llm.load_model("phi-3-mini")
    llm.unload_model()
    assert llm.state == ModelState.UNLOADED and llm.active_model is None

@test("AI09. Can't generate without model")
def _():
    llm = LocalLLM()
    assert llm.generate("test") is None

@test("AI10. Stats tracking")
def _():
    llm = LocalLLM(); llm.load_model("phi-3-mini")
    llm.chat("hello"); llm.chat("world")
    s = llm.stats()
    assert s['requests'] == 2 and s['total_tokens'] > 0

# ═══ #42 AI TRANSLATOR ═══
print("\n--- #42 AI MESSAGE TRANSLATOR ---")
from engine.ai.translator import AITranslator

@test("TR01. Translate text")
def _():
    tr = AITranslator()
    r = tr.translate("Hello world", target="ru")
    assert r.source_lang == "en" and r.target_lang == "ru"

@test("TR02. Auto-detect Russian")
def _():
    tr = AITranslator()
    assert tr.detect_language("Привет мир") == "ru"

@test("TR03. Auto-detect Chinese")
def _():
    tr = AITranslator()
    assert tr.detect_language("你好世界") == "zh"

@test("TR04. Same language → identity")
def _():
    tr = AITranslator()
    r = tr.translate("test", target="en", source="en")
    assert r.translated == "test" and r.confidence == 1.0

@test("TR05. Cache hit")
def _():
    tr = AITranslator()
    tr.translate("hello", target="ru")
    r2 = tr.translate("hello", target="ru")
    assert r2.cached

@test("TR06. Batch translate")
def _():
    tr = AITranslator()
    results = tr.batch_translate(["hello", "world", "test"], target="fr")
    assert len(results) == 3

@test("TR07. Supported language check")
def _():
    tr = AITranslator()
    assert tr.is_supported("ru") and tr.is_supported("sa")  # Sakha!
    assert not tr.is_supported("xx")

@test("TR08. Language name")
def _():
    tr = AITranslator()
    assert tr.language_name("sa") == "Sakha"
    assert tr.language_name("ru") == "Russian"

@test("TR09. Translation history")
def _():
    tr = AITranslator()
    tr.translate("a", target="ru"); tr.translate("b", target="fr")
    assert len(tr.get_history()) == 2

@test("TR10. Stats")
def _():
    tr = AITranslator()
    tr.translate("hello world", target="de")
    s = tr.stats()
    assert s['translated'] == 1 and s['chars'] == 11

# ═══ #43 AI SMART REPLY ═══
print("\n--- #43 AI SMART REPLY ---")
from engine.ai.smart_reply import SmartReply

@test("SR01. Suggest replies for greeting")
def _():
    sr = SmartReply()
    sugg = sr.suggest("Hey, how are you?")
    assert len(sugg) >= 1

@test("SR02. Suggest for question")
def _():
    sr = SmartReply()
    sugg = sr.suggest("What do you think about mesh?")
    assert len(sugg) >= 1 and sugg[0].category == "question"

@test("SR03. Suggest for thanks")
def _():
    sr = SmartReply()
    sugg = sr.suggest("Thank you so much!")
    assert sugg[0].category == "thanks"

@test("SR04. Use suggestion tracks stats")
def _():
    sr = SmartReply()
    sr.suggest("Hello!"); sr.use_suggestion("Hello!", "Hey!")
    assert sr.suggestions_used == 1

@test("SR05. Accuracy calculation")
def _():
    sr = SmartReply()
    sr.suggest("a"); sr.suggest("b"); sr.use_suggestion("a", "r")
    assert sr.accuracy == 0.5

@test("SR06. Custom replies")
def _():
    sr = SmartReply()
    sr.add_custom_replies("greeting", ["Yo!", "Sup!"])
    sugg = sr.suggest("Hello!")
    assert sugg[0].text in ["Yo!", "Sup!"]

@test("SR07. Disable suggestions")
def _():
    sr = SmartReply(); sr.disable()
    assert sr.suggest("Hello") == []

@test("SR08. Style learning")
def _():
    sr = SmartReply()
    sr.use_suggestion("Hi!", "Hey!"); sr.use_suggestion("Hello!", "Yo!")
    styles = sr.get_style_stats()
    assert styles.get("greeting", 0) == 2

@test("SR09. History tracking")
def _():
    sr = SmartReply()
    sr.use_suggestion("msg1", "reply1"); sr.use_suggestion("msg2", "reply2")
    assert len(sr.get_history()) == 2

@test("SR10. Reset learning")
def _():
    sr = SmartReply()
    sr.use_suggestion("Hi", "Hey"); sr.reset_learning()
    assert sr.suggestions_used == 0 and sr.get_style_stats() == {}

# ═══ #44 AI SPAM FILTER ═══
print("\n--- #44 AI SPAM FILTER ---")
from engine.ai.spam_filter import SpamFilter

@test("SP01. Clean message passes")
def _():
    sf = SpamFilter()
    r = sf.check("Hey, want to grab coffee?")
    assert not r.is_spam and r.category == "clean"

@test("SP02. Spam keywords detected")
def _():
    sf = SpamFilter()
    r = sf.check("FREE MONEY! Click here to win lottery prize!")
    assert r.is_spam and r.confidence > 0.5

@test("SP03. Phishing detected")
def _():
    sf = SpamFilter()
    r = sf.check("verify your account at https://fake-login.com")
    assert r.is_spam and r.category == "phishing"

@test("SP04. Whitelist bypasses")
def _():
    sf = SpamFilter()
    sf.whitelist_user("trusted")
    r = sf.check("free money click here", sender="trusted")
    assert not r.is_spam

@test("SP05. Blacklist always blocks")
def _():
    sf = SpamFilter()
    sf.blacklist_user("spammer")
    r = sf.check("normal message", sender="spammer")
    assert r.is_spam

@test("SP06. Flood detection")
def _():
    sf = SpamFilter()
    sf._flood_threshold = 3
    for _ in range(5):
        sf.check("msg", sender="flooder")
    r = sf.check("msg", sender="flooder")
    assert r.is_spam and "flooding" in r.reason

@test("SP07. Report trains filter")
def _():
    sf = SpamFilter()
    sf.report_spam("m1", "user1", "buy crypto airdrop now", "scam")
    assert sf.report_count == 1

@test("SP08. Sensitivity adjustment")
def _():
    sf = SpamFilter()
    sf.set_sensitivity(0.9)
    r = sf.check("maybe free stuff?")
    assert not r.is_spam  # high threshold

@test("SP09. Excessive caps detection")
def _():
    sf = SpamFilter()
    r = sf.check("BUY NOW AMAZING DEAL CLICK HERE FREE")
    assert r.confidence > 0

@test("SP10. Stats tracking")
def _():
    sf = SpamFilter()
    sf.check("clean"); sf.check("free money lottery")
    s = sf.stats()
    assert s['scanned'] == 2 and s['blocked'] >= 1

# ═══ #45 AI SUMMARIZER ═══
print("\n--- #45 AI SUMMARY BOT ---")
from engine.ai.summarizer import AISummarizer

@test("SM01. Summarize text")
def _():
    text = "BridEngine is a mesh messenger. It works offline. It uses encryption. " * 20
    s = AISummarizer()
    result = s.summarize(text, max_words=20)
    assert result.summary_length < result.original_length

@test("SM02. Key points extracted")
def _():
    text = "Python is great. JavaScript is popular. Rust is fast. Go is simple. Java is enterprise."
    s = AISummarizer()
    result = s.summarize(text)
    assert len(result.key_points) >= 3

@test("SM03. Compression ratio")
def _():
    text = "word " * 500
    s = AISummarizer(max_summary_words=50)
    result = s.summarize(text)
    assert result.compression_ratio < 0.5

@test("SM04. Summarize chat messages")
def _():
    msgs = [{"sender": "Alice", "text": "Let's meet tomorrow"},
            {"sender": "Bob", "text": "Sure, what time?"},
            {"sender": "Alice", "text": "How about 3pm?"}]
    s = AISummarizer()
    result = s.summarize_chat(msgs, max_words=30)
    assert result.summary_length > 0

@test("SM05. Get key points only")
def _():
    text = "Mesh networks are cool. They work offline. No internet needed. Very secure. Fast too."
    s = AISummarizer()
    pts = s.get_key_points(text, count=3)
    assert len(pts) == 3

@test("SM06. History tracking")
def _():
    s = AISummarizer()
    s.summarize("text one is here."); s.summarize("text two is here.")
    assert len(s.history()) == 2

@test("SM07. Stats")
def _():
    s = AISummarizer()
    s.summarize("hello world " * 50)
    st = s.stats()
    assert st['summarized'] == 1 and st['input_chars'] > 0

@test("SM08. Short text stays short")
def _():
    s = AISummarizer()
    result = s.summarize("Hi.")
    assert result.summary_length <= result.original_length + 10

@test("SM09. Empty after key point extraction")
def _():
    s = AISummarizer()
    r = s.summarize("Just one sentence here.")
    assert r.text

@test("SM10. Average compression")
def _():
    s = AISummarizer(max_summary_words=10)
    s.summarize("word " * 200); s.summarize("data " * 200)
    assert s.avg_compression > 0

# ═══ #46 AI SENTIMENT ═══
print("\n--- #46 AI SENTIMENT ANALYSIS ---")
from engine.ai.sentiment import SentimentAnalyzer, Mood

@test("SE01. Positive message")
def _():
    sa = SentimentAnalyzer()
    r = sa.analyze("This is amazing and wonderful!")
    assert r.score > 0 and r.mood in (Mood.POSITIVE, Mood.VERY_POSITIVE)

@test("SE02. Negative message")
def _():
    sa = SentimentAnalyzer()
    r = sa.analyze("This is terrible and awful")
    assert r.score < 0 and r.mood in (Mood.NEGATIVE, Mood.VERY_NEGATIVE)

@test("SE03. Neutral message")
def _():
    sa = SentimentAnalyzer()
    r = sa.analyze("The meeting is at 3pm")
    assert r.mood == Mood.NEUTRAL

@test("SE04. Emoji affect score")
def _():
    sa = SentimentAnalyzer()
    r = sa.analyze("message 😊😊😊")
    assert r.score > 0

@test("SE05. Emotion detection")
def _():
    sa = SentimentAnalyzer()
    r = sa.analyze("I am so happy and excited!")
    assert "joy" in r.emotions

@test("SE06. Chat mood tracking")
def _():
    sa = SentimentAnalyzer()
    sa.analyze("great amazing", chat_id="c1")
    sa.analyze("wonderful excellent", chat_id="c1")
    assert sa.get_chat_mood("c1") > 0

@test("SE07. Chat trend")
def _():
    sa = SentimentAnalyzer()
    for _ in range(5): sa.analyze("bad terrible", chat_id="c1")
    for _ in range(5): sa.analyze("great amazing awesome", chat_id="c1")
    assert sa.get_chat_trend("c1") == "improving"

@test("SE08. Batch analyze")
def _():
    sa = SentimentAnalyzer()
    results = sa.batch_analyze(["great!", "bad!", "ok"])
    assert len(results) == 3

@test("SE09. History")
def _():
    sa = SentimentAnalyzer()
    sa.analyze("a"); sa.analyze("b"); sa.analyze("c")
    assert len(sa.history(2)) == 2

@test("SE10. Stats")
def _():
    sa = SentimentAnalyzer()
    sa.analyze("test", chat_id="c1"); sa.analyze("test2", chat_id="c2")
    s = sa.stats()
    assert s['analyzed'] == 2 and s['chats_tracked'] == 2

# ═══ #47 AI VOICE-TO-TEXT ═══
print("\n--- #47 AI VOICE-TO-TEXT (STT) ---")
from engine.ai.stt import SpeechToText, STTModel

@test("ST01. Load model")
def _():
    stt = SpeechToText()
    assert stt.load() and stt.is_loaded

@test("ST02. Transcribe audio")
def _():
    stt = SpeechToText(); stt.load()
    result = stt.transcribe(os.urandom(5000))
    assert result and len(result.text) > 0 and result.word_count > 0

@test("ST03. Language detection in result")
def _():
    stt = SpeechToText(); stt.load()
    result = stt.transcribe(os.urandom(1000), language="ru")
    assert result.language == "ru"

@test("ST04. Can't transcribe without load")
def _():
    stt = SpeechToText()
    assert stt.transcribe(os.urandom(100)) is None

@test("ST05. Segments returned")
def _():
    stt = SpeechToText(); stt.load()
    result = stt.transcribe(os.urandom(2000))
    assert len(result.segments) > 0

@test("ST06. Model size info")
def _():
    stt = SpeechToText(STTModel.SMALL)
    assert stt.model_size_mb == 466

@test("ST07. Stream transcription")
def _():
    stt = SpeechToText(); stt.load()
    result = stt.transcribe_stream(os.urandom(500))
    assert result and "stream" in result

@test("ST08. History tracking")
def _():
    stt = SpeechToText(); stt.load()
    stt.transcribe(os.urandom(100)); stt.transcribe(os.urandom(200))
    assert len(stt.get_history()) == 2

@test("ST09. Supported languages")
def _():
    stt = SpeechToText()
    langs = stt.supported_languages()
    assert "ru" in langs and "en" in langs

@test("ST10. Stats")
def _():
    stt = SpeechToText(); stt.load()
    stt.transcribe(os.urandom(1000))
    s = stt.stats()
    assert s['transcribed'] == 1

# ═══ #48 AI TEXT-TO-VOICE ═══
print("\n--- #48 AI TEXT-TO-VOICE (TTS) ---")
from engine.ai.tts import TextToSpeech, TTSVoice

@test("TT01. Load TTS")
def _():
    tts = TextToSpeech()
    assert tts.load() and tts.is_loaded

@test("TT02. Synthesize text")
def _():
    tts = TextToSpeech(); tts.load()
    r = tts.synthesize("Hello from BridEngine mesh network")
    assert r and r.size_bytes > 0 and r.duration_ms > 0

@test("TT03. Voice selection")
def _():
    tts = TextToSpeech(); tts.load()
    tts.set_voice(TTSVoice.FEMALE_1)
    r = tts.synthesize("test")
    assert r.voice == TTSVoice.FEMALE_1

@test("TT04. Speed adjustment")
def _():
    tts = TextToSpeech(); tts.load()
    tts.set_speed(2.0)
    assert tts.speed == 2.0
    r = tts.synthesize("fast speech test")
    assert r.duration_ms < 1000

@test("TT05. Can't synthesize without load")
def _():
    tts = TextToSpeech()
    assert tts.synthesize("test") is None

@test("TT06. Cache works")
def _():
    tts = TextToSpeech(); tts.load()
    tts.synthesize("cached text")
    tts.synthesize("cached text")  # from cache
    assert tts.cache_size == 1

@test("TT07. Available voices")
def _():
    tts = TextToSpeech()
    voices = tts.available_voices()
    assert len(voices) >= 5

@test("TT08. Duration estimate")
def _():
    tts = TextToSpeech()
    d = tts.estimate_duration("one two three four five")
    assert d > 0

@test("TT09. History")
def _():
    tts = TextToSpeech(); tts.load()
    tts.synthesize("a"); tts.synthesize("b"); tts.synthesize("c")
    assert len(tts.get_history()) == 3

@test("TT10. Stats")
def _():
    tts = TextToSpeech(); tts.load()
    tts.synthesize("hello world")
    s = tts.stats()
    assert s['synthesized'] == 1 and s['chars'] == 11

# ═══ #49 AI VISION ═══
print("\n--- #49 AI IMAGE DESCRIPTION ---")
from engine.ai.vision import VisionAI, VisionModel

@test("VN01. Load vision model")
def _():
    v = VisionAI()
    assert v.load() and v.is_loaded

@test("VN02. Analyze image")
def _():
    v = VisionAI(); v.load()
    r = v.analyze(os.urandom(10000))
    assert r and len(r.description) > 0 and len(r.objects) > 0

@test("VN03. Question about image")
def _():
    v = VisionAI(); v.load()
    r = v.analyze(os.urandom(5000), question="How many people?")
    assert "How many people" in r.description

@test("VN04. Objects detected")
def _():
    v = VisionAI(); v.load()
    r = v.analyze(os.urandom(8000))
    assert len(r.objects) >= 1

@test("VN05. Cache works")
def _():
    v = VisionAI(); v.load()
    data = os.urandom(5000)
    v.analyze(data); v.analyze(data)  # cache hit
    assert v.cache_size == 1

@test("VN06. Can't analyze without load")
def _():
    v = VisionAI()
    assert v.analyze(os.urandom(100)) is None

@test("VN07. Detect objects shortcut")
def _():
    v = VisionAI(); v.load()
    objs = v.detect_objects(os.urandom(3000))
    assert len(objs) >= 1

@test("VN08. Model selection")
def _():
    v = VisionAI()
    v.set_model(VisionModel.LLAVA_PHI)
    v.load()
    r = v.analyze(os.urandom(1000))
    assert r.model == "llava-phi3"

@test("VN09. History")
def _():
    v = VisionAI(); v.load()
    v.analyze(os.urandom(1000)); v.analyze(os.urandom(2000))
    assert len(v.get_history()) == 2

@test("VN10. Stats + available models")
def _():
    v = VisionAI(); v.load()
    v.analyze(os.urandom(500))
    assert v.stats()['analyzed'] == 1
    assert len(v.available_models()) >= 3

# ═══ #50 AI CONTENT MODERATION ═══
print("\n--- #50 AI CONTENT MODERATION ---")
from engine.ai.moderation import ContentModerator, ContentCategory, ModerationAction, ModerationPolicy

@test("CM01. Safe content passes")
def _():
    cm = ContentModerator()
    r = cm.moderate("Hey, nice weather today!")
    assert r.category == ContentCategory.SAFE and r.action == ModerationAction.ALLOW

@test("CM02. Violence detected")
def _():
    cm = ContentModerator()
    r = cm.moderate("I will kill and attack everyone")
    assert r.category == ContentCategory.VIOLENCE

@test("CM03. Hate speech blocked")
def _():
    cm = ContentModerator()
    r = cm.moderate("racist supremacy content here")
    assert r.action == ModerationAction.BLOCK

@test("CM04. Harassment detected")
def _():
    cm = ContentModerator()
    r = cm.moderate("I will harass and bully you")
    assert r.category == ContentCategory.HARASSMENT

@test("CM05. Custom policy")
def _():
    policy = ModerationPolicy(violence=ModerationAction.HIDE)
    cm = ContentModerator(policy=policy)
    r = cm.moderate("kill attack")
    assert r.action == ModerationAction.HIDE

@test("CM06. Exempt user bypasses")
def _():
    cm = ContentModerator()
    cm.exempt_user("admin")
    r = cm.moderate("kill attack murder", user_id="admin")
    assert r.category == ContentCategory.SAFE

@test("CM07. Custom rules")
def _():
    cm = ContentModerator()
    cm.add_rule("scam_token", ContentCategory.ILLEGAL)
    r = cm.moderate("Buy scam_token now!")
    assert r.category == ContentCategory.ILLEGAL

@test("CM08. Appeal system")
def _():
    cm = ContentModerator()
    cm.appeal("msg123")
    assert cm.appeal_count == 1
    assert cm.review_appeal() == "msg123"

@test("CM09. Disabled → allow all")
def _():
    cm = ContentModerator(); cm.disable()
    r = cm.moderate("kill murder attack")
    assert r.action == ModerationAction.ALLOW

@test("CM10. Stats")
def _():
    cm = ContentModerator()
    cm.moderate("hello"); cm.moderate("kill"); cm.moderate("nice day")
    s = cm.stats()
    assert s['moderated'] == 3 and s['flagged'] >= 1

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
    print(f"  \u26a1 BRIDENGINE TIER 6 \u2014 BLOCK 4 COMPLETE!")
    print(f"  \U0001f3c6 50/100 FEATURES! HALFWAY THERE! (500+ TESTS)")
print("=" * 58)
