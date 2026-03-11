"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE XII — AI NEXUS (Bosses 75-80)                         ║
║  Ollama LLM, URUI Assistant, Whisper STT, Smart Reply,       ║
║  Chat Summary, Smart Compose                                 ║
╚══════════════════════════════════════════════════════════════╝
"""
import pathlib
BASE = pathlib.Path(".")
results = []

def boss(num, name, hp):
    def decorator(fn):
        def wrapper():
            print(f"\n⚔️  BOSS {num}: {name} (HP {hp})")
            try:
                fn()
                results.append((num, name, "✅ DEFEATED"))
                print(f"  🏆 BOSS {num} DEFEATED!")
            except Exception as e:
                results.append((num, name, f"❌ {e}"))
                print(f"  💀 BOSS {num} SURVIVED: {e}")
        return wrapper
    return decorator


@boss(75, "OLLAMA LOCAL LLM", 3)
def boss75():
    p = BASE / "engine" / "ai" / "ollama.py"
    code = """\"\"\"\"Ollama Local LLM — run AI models locally.\"\"\"
import json


class OllamaClient:
    DEFAULT_URL = "http://localhost:11434"

    def __init__(self, base_url=None, model="llama3"):
        self.url = base_url or self.DEFAULT_URL
        self.model = model

    async def generate(self, prompt, system=None, temperature=0.7):
        try:
            import aiohttp
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": temperature},
            }
            if system:
                payload["system"] = system

            async with aiohttp.ClientSession() as s:
                async with s.post(f"{self.url}/api/generate", json=payload) as r:
                    data = await r.json()
                    return data.get("response", "")
        except Exception as e:
            return f"[Ollama offline: {e}]"

    async def chat(self, messages, temperature=0.7):
        try:
            import aiohttp
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature},
            }
            async with aiohttp.ClientSession() as s:
                async with s.post(f"{self.url}/api/chat", json=payload) as r:
                    data = await r.json()
                    return data.get("message", {}).get("content", "")
        except Exception:
            return "[Ollama unavailable]"

    async def list_models(self):
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                async with s.get(f"{self.url}/api/tags") as r:
                    data = await r.json()
                    return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    def is_available(self):
        try:
            import urllib.request
            urllib.request.urlopen(f"{self.url}/api/tags", timeout=2)
            return True
        except Exception:
            return False
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Ollama: generate/chat/list_models, async aiohttp, offline fallback")


@boss(76, "URUI AI ASSISTANT", 3)
def boss76():
    p = BASE / "engine" / "ai" / "assistant.py"
    code = """\"\"\"\"URUI AI Assistant — built-in chat AI with context.\"\"\"


class AIAssistant:
    SYSTEM_PROMPT = (
        "You are URUI, a helpful AI assistant built into BridNet messenger. "
        "Be concise, friendly, and helpful. You can help with writing, "
        "translation, coding, summarization, and general questions."
    )
    MAX_CONTEXT = 10  # messages

    def __init__(self, ollama_client):
        self.llm = ollama_client
        self._history = []

    async def ask(self, user_message):
        self._history.append({"role": "user", "content": user_message})

        # Trim context
        context = self._history[-self.MAX_CONTEXT:]
        messages = [{"role": "system", "content": self.SYSTEM_PROMPT}] + context

        response = await self.llm.chat(messages)
        self._history.append({"role": "assistant", "content": response})
        return response

    def clear_history(self):
        self._history.clear()

    async def translate(self, text, target_lang="English"):
        prompt = f"Translate to {target_lang}: {text}"
        return await self.llm.generate(prompt, system="You are a translator. Output only the translation.")

    async def explain_code(self, code):
        prompt = f"Explain this code briefly:\n```\n{code}\n```"
        return await self.llm.generate(prompt)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  URUI: ask/translate/explain_code, 10-msg context, system prompt")


@boss(77, "WHISPER VOICE-TO-TEXT", 3)
def boss77():
    p = BASE / "engine" / "ai" / "whisper.py"
    code = """\"\"\"\"Whisper Voice-to-Text — local or API transcription.\"\"\"
import subprocess, os, tempfile


class WhisperSTT:
    MODELS = ["tiny", "base", "small", "medium"]

    def __init__(self, model="tiny"):
        self.model = model
        self._available = None

    def is_available(self):
        if self._available is None:
            try:
                result = subprocess.run(["whisper", "--help"], capture_output=True, timeout=5)
                self._available = result.returncode == 0
            except Exception:
                self._available = False
        return self._available

    def transcribe(self, audio_path, language=None):
        if not self.is_available():
            return self._fallback_transcribe(audio_path)

        cmd = ["whisper", audio_path, "--model", self.model, "--output_format", "txt"]
        if language:
            cmd.extend(["--language", language])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return result.stdout.strip()
        except Exception as e:
            return f"[Transcription error: {e}]"

    def transcribe_bytes(self, audio_bytes, ext=".opus"):
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            f.write(audio_bytes)
            tmp = f.name
        try:
            return self.transcribe(tmp)
        finally:
            os.unlink(tmp)

    def _fallback_transcribe(self, path):
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.AudioFile(path) as src:
                audio = r.record(src)
            return r.recognize_google(audio)
        except Exception:
            return "[No STT engine available]"
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Whisper: CLI/API, 4 models, bytes input, Google STT fallback")


@boss(78, "SMART REPLY 3", 2)
def boss78():
    p = BASE / "engine" / "ai" / "smart_reply.py"
    code = """\"\"\"\"Smart Reply — 3 contextual quick reply suggestions.\"\"\"


class SmartReply:
    QUICK_REPLIES = {
        "greeting": ["Hey!", "Hello! 👋", "Hi, how are you?"],
        "thanks": ["You're welcome!", "No problem! 😊", "Happy to help!"],
        "question": ["Let me check", "Good question!", "I'll get back to you"],
        "agreement": ["Sounds good! 👍", "Sure!", "I agree"],
        "time": ["Give me a sec", "On my way!", "Be right there"],
        "farewell": ["See you! 👋", "Bye!", "Talk later!"],
    }

    def __init__(self, ollama=None):
        self.llm = ollama

    def get_suggestions(self, last_message):
        text = last_message.lower()

        if any(w in text for w in ["hi", "hello", "hey", "привет"]):
            return self.QUICK_REPLIES["greeting"]
        if any(w in text for w in ["thank", "thanks", "спасибо"]):
            return self.QUICK_REPLIES["thanks"]
        if "?" in text:
            return self.QUICK_REPLIES["question"]
        if any(w in text for w in ["bye", "пока", "see you"]):
            return self.QUICK_REPLIES["farewell"]
        if any(w in text for w in ["when", "time", "когда"]):
            return self.QUICK_REPLIES["time"]

        return self.QUICK_REPLIES["agreement"]

    async def get_ai_suggestions(self, context, count=3):
        if not self.llm:
            return self.get_suggestions(context[-1] if context else "")
        prompt = f"Given this chat context, suggest {count} short replies (1-5 words each):\n{context}"
        response = await self.llm.generate(prompt, system="Output only the replies, one per line.")
        lines = [l.strip() for l in response.strip().split("\n") if l.strip()]
        return lines[:count]
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  SmartReply: 6 categories quick replies + AI-powered suggestions")


@boss(79, "CHAT SUMMARY", 2)
def boss79():
    p = BASE / "engine" / "ai" / "summary.py"
    code = """\"\"\"\"Chat Summary — AI-powered conversation summarization.\"\"\"


class ChatSummary:
    MAX_MESSAGES = 100

    def __init__(self, ollama=None):
        self.llm = ollama

    async def summarize(self, messages):
        if not self.llm:
            return self._basic_summary(messages)

        text = "\n".join([f"{m.get('sender','?')}: {m.get('text','')}" for m in messages[:self.MAX_MESSAGES]])
        prompt = f"Summarize this conversation in 2-3 sentences:\n{text}"
        return await self.llm.generate(prompt, system="Be concise. Output only the summary.")

    def _basic_summary(self, messages):
        count = len(messages)
        senders = set(m.get("sender", "?") for m in messages)
        return f"{count} messages from {len(senders)} participants"

    async def key_points(self, messages):
        if not self.llm:
            return ["No AI available for key points extraction"]
        text = "\n".join([f"{m.get('text','')}" for m in messages[:self.MAX_MESSAGES]])
        prompt = f"Extract 3-5 key points from this conversation:\n{text}"
        return await self.llm.generate(prompt, system="Output bullet points only.")
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Summary: AI summarize + key_points, basic fallback")


@boss(80, "SMART COMPOSE ghost text", 2)
def boss80():
    p = BASE / "engine" / "ai" / "compose.py"
    code = """\"\"\"\"Smart Compose — ghost text completion as you type.\"\"\"
import time


class SmartCompose:
    DEBOUNCE = 0.5  # seconds

    def __init__(self, ollama=None):
        self.llm = ollama
        self._last_input = ""
        self._last_time = 0
        self._suggestion = ""

    async def on_input(self, text, context=None):
        now = time.time()
        if now - self._last_time < self.DEBOUNCE:
            return self._suggestion

        self._last_input = text
        self._last_time = now

        if not self.llm or len(text) < 5:
            self._suggestion = ""
            return ""

        prompt = f"Complete this message (output ONLY the completion, not the original): {text}"
        if context:
            prompt = f"Context: {context}\n{prompt}"

        try:
            completion = await self.llm.generate(prompt, system="Complete the sentence naturally. Output only the missing words.", temperature=0.3)
            self._suggestion = completion.strip()
        except Exception:
            self._suggestion = ""

        return self._suggestion

    def accept(self):
        result = self._last_input + self._suggestion
        self._suggestion = ""
        return result

    def dismiss(self):
        self._suggestion = ""
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  SmartCompose: ghost text, 0.5s debounce, accept/dismiss")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE XII — AI NEXUS")
    print("=" * 60)
    for fn in [boss75,boss76,boss77,boss78,boss79,boss80]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE XII COMPLETE: {d}/6 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE XIII — BEYOND REALM (Bosses 81-88)")
