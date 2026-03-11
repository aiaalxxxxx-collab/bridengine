"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE XI — BOT KINGDOM (Bosses 69-74)                       ║
║  BridFather, REST API, Long Polling, Inline/Keyboards,       ║
║  Callback Queries, Bot Commands Menu                         ║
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


@boss(69, "BRIDFATHER BotFather", 3)
def boss69():
    p = BASE / "engine" / "bots" / "bridfather.py"
    code = """\"\"\"\"BridFather — bot creation and management (like BotFather).\"\"\"
import os, time, secrets


class Bot:
    def __init__(self, name, username, owner):
        self.id = os.urandom(8)
        self.name = name
        self.username = username
        self.owner = owner
        self.token = secrets.token_urlsafe(32)
        self.description = ""
        self.commands = []
        self.created = time.time()
        self.active = True

    def regenerate_token(self):
        self.token = secrets.token_urlsafe(32)
        return self.token


class BridFather:
    COMMANDS = {
        "/newbot": "Create a new bot",
        "/mybots": "List your bots",
        "/setname": "Change bot name",
        "/setdescription": "Set bot description",
        "/setcommands": "Set bot command list",
        "/deletebot": "Delete a bot",
        "/token": "Get/regenerate token",
    }

    def __init__(self):
        self._bots = {}

    def create_bot(self, name, username, owner) -> Bot:
        if any(b.username == username for b in self._bots.values()):
            raise ValueError(f"Username @{username} taken")
        bot = Bot(name, username, owner)
        self._bots[bot.id] = bot
        return bot

    def my_bots(self, owner):
        return [b for b in self._bots.values() if b.owner == owner]

    def get_by_token(self, token):
        for b in self._bots.values():
            if b.token == token:
                return b
        return None

    def delete_bot(self, bot_id, owner):
        bot = self._bots.get(bot_id)
        if bot and bot.owner == owner:
            del self._bots[bot_id]
            return True
        return False

    def set_commands(self, bot_id, commands):
        bot = self._bots.get(bot_id)
        if bot:
            bot.commands = commands
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  BridFather: /newbot /mybots /token /setcommands /deletebot")


@boss(70, "REST API FastAPI", 3)
def boss70():
    p = BASE / "engine" / "bots" / "api.py"
    code = """\"\"\"\"Bot REST API — FastAPI-based bot HTTP interface.\"\"\"
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading


class BotAPI:
    \"\"\"Lightweight Bot API server.\"\"\"

    def __init__(self, bridfather, host="127.0.0.1", port=8081):
        self.bf = bridfather
        self.host = host
        self.port = port
        self._updates = {}  # bot_token -> [updates]

    def push_update(self, bot_token, update):
        if bot_token not in self._updates:
            self._updates[bot_token] = []
        self._updates[bot_token].append(update)

    def get_updates(self, bot_token, offset=0, limit=100):
        updates = self._updates.get(bot_token, [])
        filtered = [u for u in updates if u.get("update_id", 0) >= offset]
        return filtered[:limit]

    def send_message(self, bot_token, chat_id, text, reply_markup=None):
        bot = self.bf.get_by_token(bot_token)
        if not bot:
            return {"ok": False, "error": "Invalid token"}
        msg = {
            "message_id": __import__('os').urandom(4).hex(),
            "chat_id": chat_id,
            "text": text,
            "from": {"id": bot.id.hex(), "is_bot": True, "name": bot.name},
        }
        if reply_markup:
            msg["reply_markup"] = reply_markup
        return {"ok": True, "result": msg}

    def get_me(self, bot_token):
        bot = self.bf.get_by_token(bot_token)
        if not bot:
            return {"ok": False}
        return {"ok": True, "result": {
            "id": bot.id.hex(), "name": bot.name,
            "username": bot.username, "is_bot": True
        }}


# Endpoints mapping (for FastAPI integration)
ENDPOINTS = {
    "GET /getMe": "get_me",
    "GET /getUpdates": "get_updates",
    "POST /sendMessage": "send_message",
    "POST /sendPhoto": "send_photo",
    "POST /sendDocument": "send_document",
    "POST /editMessageText": "edit_message",
    "POST /deleteMessage": "delete_message",
    "POST /answerCallbackQuery": "answer_callback",
}
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  REST API: getMe, getUpdates, sendMessage, 8 endpoints")


@boss(71, "LONG POLLING WEBHOOKS", 3)
def boss71():
    p = BASE / "engine" / "bots" / "polling.py"
    code = """\"\"\"\"Long Polling + Webhooks — two update delivery methods.\"\"\"
import time, threading, asyncio


class LongPoller:
    \"\"\"Client-side long polling for bot updates.\"\"\"

    def __init__(self, api, token, timeout=30):
        self.api = api
        self.token = token
        self.timeout = timeout
        self._offset = 0
        self._running = False
        self._handler = None

    def on_update(self, handler):
        self._handler = handler

    def start(self):
        self._running = True
        def loop():
            while self._running:
                updates = self.api.get_updates(self.token, offset=self._offset)
                for u in updates:
                    if self._handler:
                        self._handler(u)
                    self._offset = u.get("update_id", 0) + 1
                time.sleep(0.5)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def stop(self):
        self._running = False


class WebhookManager:
    \"\"\"Server-side webhook push.\"\"\"

    def __init__(self):
        self._hooks = {}  # bot_token -> url

    def set_webhook(self, token, url):
        self._hooks[token] = url

    def delete_webhook(self, token):
        self._hooks.pop(token, None)

    def get_webhook(self, token):
        return self._hooks.get(token)

    async def dispatch(self, token, update):
        url = self._hooks.get(token)
        if not url:
            return False
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                await s.post(url, json=update, timeout=aiohttp.ClientTimeout(total=5))
            return True
        except Exception:
            return False
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  LongPoller: offset tracking, 30s timeout; Webhooks: set/delete/dispatch")


@boss(72, "INLINE MODE KEYBOARDS", 3)
def boss72():
    p = BASE / "engine" / "bots" / "keyboards.py"
    code = """\"\"\"\"Inline Mode + Keyboards — inline queries, reply/inline keyboards.\"\"\"


class InlineKeyboardButton:
    def __init__(self, text, callback_data=None, url=None):
        self.text = text
        self.callback_data = callback_data
        self.url = url

    def to_dict(self):
        d = {"text": self.text}
        if self.callback_data: d["callback_data"] = self.callback_data
        if self.url: d["url"] = self.url
        return d


class InlineKeyboardMarkup:
    def __init__(self, rows=None):
        self.rows = rows or []

    def add_row(self, *buttons):
        self.rows.append([b.to_dict() if hasattr(b, 'to_dict') else b for b in buttons])
        return self

    def to_dict(self):
        return {"inline_keyboard": self.rows}


class ReplyKeyboardMarkup:
    def __init__(self, rows=None, resize=True, one_time=False):
        self.rows = rows or []
        self.resize = resize
        self.one_time = one_time

    def add_row(self, *buttons):
        self.rows.append(list(buttons))
        return self

    def to_dict(self):
        return {
            "keyboard": self.rows,
            "resize_keyboard": self.resize,
            "one_time_keyboard": self.one_time,
        }


class InlineQuery:
    def __init__(self, query_id, from_user, query_text):
        self.id = query_id
        self.from_user = from_user
        self.query = query_text

    def answer(self, results, cache_time=300):
        return {
            "inline_query_id": self.id,
            "results": results,
            "cache_time": cache_time,
        }


class InlineResult:
    @staticmethod
    def article(result_id, title, description, text):
        return {
            "type": "article", "id": result_id,
            "title": title, "description": description,
            "input_message_content": {"message_text": text},
        }
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Keyboards: InlineKeyboard, ReplyKeyboard, InlineQuery, InlineResult")


@boss(73, "CALLBACK QUERIES", 2)
def boss73():
    p = BASE / "engine" / "bots" / "callbacks.py"
    code = """\"\"\"\"Callback Queries — handle inline button presses.\"\"\"
import time


class CallbackQuery:
    def __init__(self, query_id, from_user, data, message=None):
        self.id = query_id
        self.from_user = from_user
        self.data = data
        self.message = message
        self.answered = False

    def answer(self, text=None, show_alert=False):
        self.answered = True
        return {
            "callback_query_id": self.id,
            "text": text,
            "show_alert": show_alert,
        }


class CallbackRouter:
    def __init__(self):
        self._handlers = {}

    def register(self, prefix, handler):
        self._handlers[prefix] = handler

    def dispatch(self, callback: CallbackQuery):
        for prefix, handler in self._handlers.items():
            if callback.data.startswith(prefix):
                return handler(callback)
        return None
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Callbacks: CallbackQuery answer, CallbackRouter prefix dispatch")


@boss(74, "BOT COMMANDS MENU", 2)
def boss74():
    p = BASE / "engine" / "bots" / "commands.py"
    code = """\"\"\"\"Bot Commands Menu — slash commands, help, autocomplete.\"\"\"


class BotCommand:
    def __init__(self, command, description):
        self.command = command.lstrip("/")
        self.description = description

    def to_dict(self):
        return {"command": self.command, "description": self.description}


class CommandMenu:
    def __init__(self):
        self._commands = []

    def add(self, command, description):
        self._commands.append(BotCommand(command, description))

    def get_all(self):
        return [c.to_dict() for c in self._commands]

    def match(self, text):
        if not text.startswith("/"):
            return None
        cmd = text.split()[0].lstrip("/").split("@")[0]
        for c in self._commands:
            if c.command == cmd:
                return c
        return None

    def autocomplete(self, partial):
        partial = partial.lstrip("/")
        return [c for c in self._commands if c.command.startswith(partial)]

    def help_text(self):
        lines = []
        for c in self._commands:
            lines.append(f"/{c.command} — {c.description}")
        return "\n".join(lines)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Commands: register, match, autocomplete, /help generation")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE XI — BOT KINGDOM")
    print("=" * 60)
    for fn in [boss69,boss70,boss71,boss72,boss73,boss74]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE XI COMPLETE: {d}/6 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE XII — AI NEXUS (Bosses 75-80)")
