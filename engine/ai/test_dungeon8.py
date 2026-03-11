"""TEST DUNGEON 8: AI CORE — Bosses 34-36."""
import asyncio
import struct

passed = 0
failed = 0
failed_names = []

def test(name, condition):
    global passed, failed
    if condition:
        print(f"  \u2705 {name}")
        passed += 1
    else:
        print(f"  \u274C {name}")
        failed += 1
        failed_names.append(name)

import time
t0 = time.time()

# ═══════════════════════════════════════════════════════════
# BOSS 34: OLLAMA BRIDGE
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 34: OLLAMA BRIDGE")
print("=" * 50)
from engine.ai.ollama import (OllamaClient, Urui, ChatContext, Message,
                                Role, SmartReply, GenerateResponse, ModelInfo,
                                OllamaError, ConnectionError, ModelNotFoundError)

# Test 1: Client creation
client = OllamaClient(host="http://localhost:11434", default_model="llama3.2")
test("Client created", client.host == "http://localhost:11434")
test("Default model", client.default_model == "llama3.2")
test("Not connected initially", not client.is_connected)

# Test 2: Connection
connected = asyncio.get_event_loop().run_until_complete(client.connect())
test("Connect to Ollama", connected and client.is_connected)

# Test 3: Model management
client._add_model("llama3.2", size=2_000_000_000)
client._add_model("mistral", size=4_000_000_000)
models = asyncio.get_event_loop().run_until_complete(client.list_models())
test("List models", len(models) == 2)
test("Model names", models[0].name == "llama3.2")

# Test 4: Chat
messages = [{"role": "user", "content": "Hello!"}]
resp = asyncio.get_event_loop().run_until_complete(client.chat(messages))
test("Chat response", isinstance(resp, GenerateResponse))
test("Response has content", len(resp.content) > 0)
test("Response done", resp.done)

# Test 5: Model not found
try:
    asyncio.get_event_loop().run_until_complete(
        client.chat(messages, model="nonexistent"))
    test("Model not found error", False)
except ModelNotFoundError:
    test("Model not found error", True)

# Test 6: Chat context
ctx = ChatContext(system_prompt="You are helpful.", max_history=5)
ctx.add_message(Role.USER, "Hi")
ctx.add_message(Role.ASSISTANT, "Hello!")
test("Context messages", ctx.message_count == 2)
api_msgs = ctx.get_messages_for_api()
test("API messages include system", api_msgs[0]["role"] == "system")
test("API messages count", len(api_msgs) == 3)

# Test 7: Context max history
for i in range(10):
    ctx.add_message(Role.USER, f"msg {i}")
test("Max history enforced", ctx.message_count <= 5)

# Test 8: Urui assistant
urui = Urui(client)
test("Urui name", urui.name == "Urui")
test("Urui has system prompt", "Urui" in urui.context.system_prompt)
answer = asyncio.get_event_loop().run_until_complete(urui.ask("What is BridEngine?"))
test("Urui responds", len(answer) > 0)
test("Urui history grows", urui.history_length == 2)

# Test 9: Smart reply
suggestions = asyncio.get_event_loop().run_until_complete(urui.suggest_replies(3))
test("Smart reply count", len(suggestions) == 3)
test("Smart replies are strings", all(isinstance(s, str) for s in suggestions))

# Test 10: Urui reset
urui.reset()
test("Urui reset", urui.history_length == 0)

# Test 11: Disconnect
asyncio.get_event_loop().run_until_complete(client.disconnect())
test("Disconnected", not client.is_connected)

# Test 12: Error when disconnected
try:
    asyncio.get_event_loop().run_until_complete(client.chat(messages))
    test("Error when disconnected", False)
except ConnectionError:
    test("Error when disconnected", True)

# ═══════════════════════════════════════════════════════════
# BOSS 35: WHISPER LOCAL
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 35: WHISPER LOCAL")
print("=" * 50)
from engine.ai.whisper import (WhisperLocal, WhisperModel, AudioBuffer,
                                 VAD, TranscriptionResult, TranscriptionSegment,
                                 RealtimeTranscriber, WhisperError)

# Test 1: AudioBuffer
buf = AudioBuffer(sample_rate=16000, channels=1, sample_width=2)
test("Buffer empty", buf.is_empty)
test("Buffer zero duration", buf.duration == 0.0)

# Test 2: Add audio data
pcm = b"\x00\x80" * 16000  # 1 second of audio (16000 samples, 2 bytes each)
buf.append(pcm)
test("Buffer has data", not buf.is_empty)
test("Buffer ~1 sec", abs(buf.duration - 1.0) < 0.01)
test("Buffer size", buf.size == 32000)

# Test 3: WAV export
wav = buf.get_wav_bytes()
test("WAV header RIFF", wav[:4] == b"RIFF")
test("WAV header WAVE", wav[8:12] == b"WAVE")
test("WAV has data", len(wav) > 44)

# Test 4: VAD
vad = VAD(threshold=0.01)
silence = b"\x00\x00" * 1000
loud = struct.pack(f"<{1000}h", *([5000] * 1000))
test("VAD silence", not vad.is_speech(silence))
test("VAD speech", vad.is_speech(loud))

# Test 5: WhisperLocal
whisper = WhisperLocal(model=WhisperModel.BASE)
test("Model not loaded", not whisper.is_loaded)
whisper.load()
test("Model loaded", whisper.is_loaded)
test("Model type", whisper.model == WhisperModel.BASE)

# Test 6: Transcription
result = whisper.transcribe("test.wav")
test("Transcription text", len(result.text) > 0)
test("Has segments", result.segment_count >= 1)
test("Segment has text", len(result.segments[0].text) > 0)
test("Segment timing", result.segments[0].end > result.segments[0].start)
test("Word count", result.word_count > 0)

# Test 7: Realtime transcriber
rt = RealtimeTranscriber(whisper, chunk_duration=1.0)
test("RT not running", not rt.is_running)

captured = []
rt.set_callback(lambda text: captured.append(text))
rt.start()
test("RT running", rt.is_running)

# Feed enough audio
rt.feed_audio(pcm)  # 1 sec
text = rt.stop()
test("RT stopped", not rt.is_running)
test("RT produced text", len(rt.full_text) > 0)

# Test 8: Model unload
whisper.unload()
test("Model unloaded", not whisper.is_loaded)

# Test 9: Error on unloaded
try:
    whisper.transcribe("test.wav")
    test("Error on unloaded", False)
except WhisperError:
    test("Error on unloaded", True)

# ═══════════════════════════════════════════════════════════
# BOSS 36: BOT RUNTIME
# ═══════════════════════════════════════════════════════════
print("\n\u2694\uFE0F  BOSS 36: BOT RUNTIME")
print("=" * 50)
from engine.ai.botruntime import (BridFather, BotSandbox, CommandHandler,
                                    BotMessage, Update, UpdateType, User, Chat,
                                    InlineButton, InlineKeyboard, BotError,
                                    InvalidTokenError, BotInfo)

# Test 1: BridFather create bot
father = BridFather()
bot = father.create_bot("test_bot", owner_id=42)
test("Bot created", isinstance(bot, BotInfo))
test("Bot username", bot.username == "test_bot")
test("Bot has token", ":" in bot.token)
test("Bot count", father.bot_count == 1)

# Test 2: Invalid username
try:
    father.create_bot("invalid_name", owner_id=42)
    test("Invalid username rejected", False)
except BotError:
    test("Invalid username rejected", True)

# Test 3: Duplicate username
try:
    father.create_bot("test_bot", owner_id=42)
    test("Duplicate rejected", False)
except BotError:
    test("Duplicate rejected", True)

# Test 4: Get bot by token
found = father.get_bot(bot.token)
test("Get bot by token", found.username == "test_bot")

# Test 5: Revoke token
old_token = bot.token
new_token = father.revoke_token(old_token)
test("Token changed", new_token != old_token)
try:
    father.get_bot(old_token)
    test("Old token invalid", False)
except InvalidTokenError:
    test("Old token invalid", True)

# Test 6: Bot sandbox
sandbox = BotSandbox(father.get_bot(new_token))
test("Sandbox created", not sandbox.is_running)
sandbox.start()
test("Sandbox running", sandbox.is_running)

# Test 7: Send message
msg = sandbox.send_message(chat_id=1, text="Hello from bot!")
test("Message sent", msg.text == "Hello from bot!")
test("Sent count", sandbox.sent_count == 1)
test("Bot is sender", msg.sender.is_bot)

# Test 8: Inline keyboard
kb = InlineKeyboard()
kb.add_row(
    InlineButton("Yes", callback_data="yes"),
    InlineButton("No", callback_data="no")
)
kb.add_row(InlineButton("Help", url="https://example.com"))
test("Keyboard rows", len(kb.rows) == 2)
test("Button count", kb.button_count == 3)
kbd = kb.to_dict()
test("Keyboard serializes", "inline_keyboard" in kbd)

msg2 = sandbox.send_message(1, "Choose:", reply_markup=kb)
test("Message with keyboard", msg2.reply_markup is not None)

# Test 9: Simulate updates
update = sandbox.simulate_update("/start", user_id=100)
test("Update created", update.type == UpdateType.COMMAND)
test("Is command", update.message.is_command)
test("Command parsed", update.message.command == "/start")

update2 = sandbox.simulate_update("Hello bot!", user_id=100)
test("Text message", update2.type == UpdateType.MESSAGE)
test("Not command", not update2.message.is_command)

# Test 10: Get updates
updates = sandbox.get_updates()
test("Get updates", len(updates) == 2)

# Test 11: Command handler
handler = CommandHandler()
start_called = []

@handler.command("/start")
async def on_start(msg):
    start_called.append(msg.text)

@handler.command("/help")
async def on_help(msg):
    pass

test("Commands registered", len(handler.registered_commands) == 2)
test("Handler found", handler.get_handler("/start") is not None)

# Test 12: Dispatch
asyncio.get_event_loop().run_until_complete(handler.dispatch(update))
test("Command dispatched", len(start_called) == 1)

# Test 13: User
user = User(id=1, first_name="John", last_name="Doe", username="johndoe")
test("Full name", user.full_name == "John Doe")

# Test 14: Message with args
update3 = sandbox.simulate_update("/echo Hello World")
test("Command args", update3.message.command_args == "Hello World")

# Test 15: Delete bot
father.delete_bot(new_token)
test("Bot deleted", father.bot_count == 0)

# ═══════════════════════════════════════════════════════════
# RESULTS
# ═══════════════════════════════════════════════════════════
elapsed = time.time() - t0
total = passed + failed
print("\n" + "=" * 60)
if failed == 0:
    print(f"\U0001F3C6 DUNGEON 8 CLEARED! All {total} tests passed in {elapsed:.2f}s")
    print(f"   BOSS 34 \u2694\uFE0F  Ollama Bridge  \u2014 DEFEATED")
    print(f"   BOSS 35 \u2694\uFE0F  Whisper Local  \u2014 DEFEATED")
    print(f"   BOSS 36 \u2694\uFE0F  Bot Runtime    \u2014 DEFEATED")
else:
    print(f"\U0001F480 DUNGEON 8: {passed}/{total} passed, {failed} failed ({elapsed:.2f}s)")
    for name in failed_names:
        print(f"   \u274C {name}")
print("=" * 60)
