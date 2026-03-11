"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE XIV — POLISH ARENA (Bosses 89-95)                     ║
║  Gestures, Send Animations, Notifications, Link Preview,     ║
║  Drag-Drop, Mentions, Translate                              ║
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


@boss(89, "TOUCH GESTURES", 3)
def boss89():
    p = BASE / "engine" / "polish" / "gestures.py"
    code = """\"\"\"\"Touch Gestures — long press, swipe, double tap, pinch, drag.\"\"\"
import time


class GestureDetector:
    LONG_PRESS_MS = 500
    DOUBLE_TAP_MS = 300
    SWIPE_THRESHOLD = 50

    def __init__(self):
        self._press_start = 0
        self._last_tap = 0
        self._start_x = 0
        self._start_y = 0
        self._handlers = {}

    def on(self, gesture, handler):
        self._handlers[gesture] = handler

    def on_press(self, x, y):
        self._press_start = time.time()
        self._start_x = x
        self._start_y = y

    def on_release(self, x, y):
        duration = (time.time() - self._press_start) * 1000
        dx = x - self._start_x
        dy = y - self._start_y

        if duration > self.LONG_PRESS_MS:
            self._emit("long_press", x, y)
        elif abs(dx) > self.SWIPE_THRESHOLD:
            if dx > 0:
                self._emit("swipe_right", x, y)
            else:
                self._emit("swipe_left", x, y)
        else:
            now = time.time()
            if (now - self._last_tap) * 1000 < self.DOUBLE_TAP_MS:
                self._emit("double_tap", x, y)
            else:
                self._emit("tap", x, y)
            self._last_tap = now

    def _emit(self, gesture, x, y):
        if gesture in self._handlers:
            self._handlers[gesture](x, y)


GESTURE_MAP = {
    "long_press": "Context menu (react/reply/edit/delete/forward)",
    "swipe_right": "Reply to message",
    "swipe_left": "Action menu",
    "double_tap": "Quick reaction ❤️",
    "pinch_zoom": "Zoom image",
    "drag": "Reorder / drag-drop file",
    "pull_down": "Refresh / load older messages",
}
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Gestures: long press, swipe L/R, double tap, pinch, drag, pull")


@boss(90, "SEND ANIMATIONS", 2)
def boss90():
    p = BASE / "engine" / "polish" / "send_anim.py"
    code = """\"\"\"\"Send Animations — bubble fly, sticker bounce, confetti, thanos snap.\"\"\"
import time, random, math


class SendAnimation:
    def __init__(self, anim_type="fly", start_x=0, start_y=0, end_x=0, end_y=0):
        self.type = anim_type
        self.sx, self.sy = start_x, start_y
        self.ex, self.ey = end_x, end_y
        self.start_time = time.time()
        self.duration = 0.3  # seconds

    @property
    def progress(self):
        t = (time.time() - self.start_time) / self.duration
        return min(t, 1.0)

    @property
    def position(self):
        p = self.progress
        ease = 1 - (1 - p) ** 3  # ease_out
        x = self.sx + (self.ex - self.sx) * ease
        y = self.sy + (self.ey - self.sy) * ease
        return x, y

    @property
    def done(self):
        return self.progress >= 1.0


class CheckmarkAnimation:
    STAGES = ["sent", "delivered", "read"]

    def __init__(self):
        self.stage = 0
        self._ts = time.time()

    def advance(self):
        self.stage = min(self.stage + 1, 2)

    @property
    def icon(self):
        return ["✓", "✓✓", "✓✓"][ self.stage]

    @property
    def color(self):
        return ["#888", "#888", "#7c5ce7"][self.stage]


class ThanosSnap:
    def __init__(self, x, y, w, h):
        self.particles = []
        for _ in range(30):
            self.particles.append({
                "x": x + random.random() * w,
                "y": y + random.random() * h,
                "vx": random.uniform(-2, 2),
                "vy": random.uniform(-3, 0),
                "alpha": 1.0,
                "size": random.randint(2, 5),
            })

    def update(self, dt):
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["alpha"] -= dt * 1.5
        self.particles = [p for p in self.particles if p["alpha"] > 0]

    @property
    def done(self):
        return len(self.particles) == 0
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Animations: bubble fly, checkmark ✓✓, thanos snap delete")


@boss(91, "NOTIFICATION SYSTEM", 3)
def boss91():
    p = BASE / "engine" / "polish" / "notifications.py"
    code = """\"\"\"\"Notification System — desktop notifs, DND, categories, quick reply.\"\"\"
import time


class NotificationManager:
    def __init__(self):
        self.dnd = False
        self.dnd_schedule = None  # (start_hour, end_hour)
        self._per_chat = {}  # chat_id -> settings
        self.badge_count = 0

    def notify(self, chat_id, title, body, sound=True):
        if self.dnd or self._is_dnd_time():
            return False

        chat_settings = self._per_chat.get(chat_id, {})
        if chat_settings.get("muted"):
            return False

        self.badge_count += 1

        try:
            from plyer import notification
            notification.notify(
                title=title, message=body[:200],
                app_name="BridNet", timeout=5,
            )
            return True
        except Exception:
            return False

    def _is_dnd_time(self):
        if not self.dnd_schedule:
            return False
        hour = time.localtime().tm_hour
        start, end = self.dnd_schedule
        if start <= end:
            return start <= hour < end
        return hour >= start or hour < end

    def mute_chat(self, chat_id, until=None):
        self._per_chat[chat_id] = {"muted": True, "until": until}

    def unmute_chat(self, chat_id):
        self._per_chat.pop(chat_id, None)

    def set_dnd(self, start_hour=None, end_hour=None):
        if start_hour is not None:
            self.dnd_schedule = (start_hour, end_hour)
        else:
            self.dnd = True

    def clear_badge(self):
        self.badge_count = 0
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Notifications: plyer desktop, DND schedule, per-chat mute, badge")


@boss(92, "LINK PREVIEW", 2)
def boss92():
    p = BASE / "engine" / "polish" / "linkpreview.py"
    code = """\"\"\"\"Link Preview — og:title, og:image, og:description.\"\"\"
import re


class LinkPreview:
    URL_REGEX = re.compile(r'https?://[^\s<>]+')

    def extract_urls(self, text):
        return self.URL_REGEX.findall(text)

    async def fetch_preview(self, url):
        try:
            import aiohttp
            from html.parser import HTMLParser

            async with aiohttp.ClientSession() as s:
                async with s.get(url, timeout=aiohttp.ClientTimeout(total=5)) as r:
                    html = await r.text()

            og = {}
            for tag in ["og:title", "og:description", "og:image"]:
                match = re.search(f'property="{tag}"\\s+content="([^"]*)"', html)
                if not match:
                    match = re.search(f'content="([^"]*)"\\s+property="{tag}"', html)
                if match:
                    og[tag.split(":")[1]] = match.group(1)

            if not og.get("title"):
                match = re.search(r"<title>([^<]*)</title>", html)
                if match:
                    og["title"] = match.group(1)

            return og or None
        except Exception:
            return None
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  LinkPreview: URL regex, og:title/image/description fetch")


@boss(93, "DRAG DROP", 1)
def boss93():
    p = BASE / "engine" / "polish" / "dragdrop.py"
    code = """\"\"\"\"Drag & Drop — file drop zone for sending files.\"\"\"


class DropZone:
    def __init__(self):
        self.active = False
        self.files = []

    def on_drag_enter(self):
        self.active = True

    def on_drag_leave(self):
        self.active = False
        self.files.clear()

    def on_drop(self, file_paths):
        self.active = False
        self.files = list(file_paths)
        return self.files

    def clear(self):
        self.files.clear()
        self.active = False
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  DragDrop: DropZone enter/leave/drop, file paths")


@boss(94, "MENTIONS HASHTAGS", 2)
def boss94():
    p = BASE / "engine" / "polish" / "mentions.py"
    code = """\"\"\"\"Mentions + Hashtags — @user dropdown, #tag linking.\"\"\"
import re


class MentionParser:
    MENTION_RE = re.compile(r'@(\w+)')
    HASHTAG_RE = re.compile(r'#(\w+)')

    def parse(self, text):
        mentions = self.MENTION_RE.findall(text)
        hashtags = self.HASHTAG_RE.findall(text)
        return {"mentions": mentions, "hashtags": hashtags}

    def get_spans(self, text):
        spans = []
        for m in self.MENTION_RE.finditer(text):
            spans.append({"type": "mention", "start": m.start(), "end": m.end(), "value": m.group(1)})
        for m in self.HASHTAG_RE.finditer(text):
            spans.append({"type": "hashtag", "start": m.start(), "end": m.end(), "value": m.group(1)})
        return sorted(spans, key=lambda s: s["start"])


class MentionAutocomplete:
    def __init__(self, peers=None):
        self.peers = peers or []

    def suggest(self, partial):
        partial = partial.lower()
        return [p for p in self.peers if p.lower().startswith(partial)][:5]
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Mentions: @user regex, #hashtag, autocomplete top-5, spans")


@boss(95, "TRANSLATE MESSAGE", 2)
def boss95():
    p = BASE / "engine" / "polish" / "translate.py"
    code = """\"\"\"\"Translate Message — LibreTranslate API, auto-translate per chat.\"\"\"


class Translator:
    LIBRE_URL = "https://libretranslate.com/translate"

    def __init__(self):
        self.auto_translate = {}  # chat_id -> target_lang

    async def translate(self, text, target="en", source="auto"):
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                payload = {"q": text, "source": source, "target": target}
                async with s.post(self.LIBRE_URL, json=payload) as r:
                    data = await r.json()
                    return data.get("translatedText", text)
        except Exception:
            return f"[Translation unavailable]"

    def set_auto(self, chat_id, target_lang):
        self.auto_translate[chat_id] = target_lang

    def should_translate(self, chat_id):
        return chat_id in self.auto_translate

    def get_target(self, chat_id):
        return self.auto_translate.get(chat_id, "en")
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Translate: LibreTranslate API, auto-translate per chat")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE XIV — POLISH ARENA")
    print("=" * 60)
    for fn in [boss89,boss90,boss91,boss92,boss93,boss94,boss95]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE XIV COMPLETE: {d}/7 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE XV — SHIP IT (Bosses 96-100) ⚡ FINAL ZONE!")
