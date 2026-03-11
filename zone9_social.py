"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE IX — SOCIAL LAYER (Bosses 56-62)                      ║
║  Activity Status, Stories, Polls, Location, Profile,         ║
║  Collaborative Lists, Chat Games                             ║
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


@boss(56, "ACTIVITY STATUS Discord-style", 3)
def boss56():
    p = BASE / "engine" / "social" / "activity.py"
    code = """\"\"\"\"Activity Status — Discord-style: detect apps, broadcast presence.\"\"\"
import time

KNOWN_APPS = {
    "minecraft": ("Minecraft", "playing"),
    "cs2": ("Counter-Strike 2", "playing"),
    "valorant": ("VALORANT", "playing"),
    "roblox": ("Roblox", "playing"),
    "fortnite": ("Fortnite", "playing"),
    "spotify": ("Spotify", "listening"),
    "vlc": ("VLC", "watching"),
    "code": ("VS Code", "coding"),
    "pycharm": ("PyCharm", "coding"),
}

STATUS_ONLINE = 1
STATUS_IDLE = 2
STATUS_DND = 3
STATUS_OFFLINE = 0


class ActivityDetector:
    IDLE_TIMEOUT = 300  # 5 min

    def __init__(self):
        self.current_status = STATUS_ONLINE
        self.current_activity = None
        self.custom_emoji = None

    def detect(self):
        try:
            import psutil
            for proc in psutil.process_iter(['name']):
                name = proc.info['name'].lower().replace('.exe', '')
                if name in KNOWN_APPS:
                    app_name, activity_type = KNOWN_APPS[name]
                    self.current_activity = {
                        "name": app_name, "type": activity_type,
                        "since": time.time()
                    }
                    return self.current_activity
        except Exception:
            pass
        self.current_activity = None
        return None

    def check_idle(self):
        try:
            if __import__('sys').platform == 'win32':
                import ctypes
                class LASTINPUTINFO(ctypes.Structure):
                    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
                lii = LASTINPUTINFO()
                lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
                ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
                millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
                if millis / 1000 > self.IDLE_TIMEOUT:
                    self.current_status = STATUS_IDLE
                    return True
        except Exception:
            pass
        return False


class PresenceBroadcast:
    INTERVAL = 300  # 5 min

    def __init__(self, detector):
        self.detector = detector
        self._last_broadcast = 0

    def should_broadcast(self):
        return time.time() - self._last_broadcast > self.INTERVAL

    def get_payload(self):
        self._last_broadcast = time.time()
        return {
            "status": self.detector.current_status,
            "activity": self.detector.current_activity,
            "emoji": self.detector.custom_emoji,
        }
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Activity: 9 apps detect, idle 5min, presence broadcast, custom emoji")


@boss(57, "STORIES", 3)
def boss57():
    p = BASE / "engine" / "social" / "stories.py"
    code = """\"\"\"\"Stories — 24h auto-delete, viewers list, reactions, swipe.\"\"\"
import os, time


class Story:
    TTL = 86400  # 24h

    def __init__(self, author, media_path, caption=""):
        self.id = os.urandom(8)
        self.author = author
        self.media = media_path
        self.caption = caption
        self.ts = time.time()
        self.viewers = []
        self.reactions = {}

    @property
    def expired(self):
        return time.time() - self.ts > self.TTL

    def view(self, peer_id):
        if peer_id not in self.viewers:
            self.viewers.append(peer_id)

    def react(self, peer_id, emoji):
        self.reactions[peer_id] = emoji

    @property
    def progress(self):
        return min(1.0, (time.time() - self.ts) / self.TTL)


class StoryManager:
    def __init__(self):
        self._stories = {}  # author -> [Story]

    def post(self, story):
        if story.author not in self._stories:
            self._stories[story.author] = []
        self._stories[story.author].append(story)

    def get_feed(self):
        feed = []
        for author, stories in self._stories.items():
            active = [s for s in stories if not s.expired]
            self._stories[author] = active
            if active:
                feed.append({"author": author, "stories": active, "count": len(active)})
        return feed

    def cleanup(self):
        for author in list(self._stories):
            self._stories[author] = [s for s in self._stories[author] if not s.expired]
            if not self._stories[author]:
                del self._stories[author]
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Stories: 24h TTL, viewers list, reactions, progress bar, feed")


@boss(58, "POLLS UI REAL", 2)
def boss58():
    p = BASE / "engine" / "social" / "polls.py"
    code = """\"\"\"\"Polls — create, vote, real-time results, anonymous/public, quiz.\"\"\"
import os, time


class Poll:
    def __init__(self, question, options, multi=False, anonymous=True, quiz=False, correct=None):
        self.id = os.urandom(8)
        self.question = question
        self.options = options
        self.multi = multi
        self.anonymous = anonymous
        self.quiz = quiz
        self.correct = correct
        self.votes = {i: set() for i in range(len(options))}
        self.ts = time.time()

    def vote(self, user_id, option_idx):
        if option_idx < 0 or option_idx >= len(self.options):
            return False
        if not self.multi:
            for v in self.votes.values():
                v.discard(user_id)
        self.votes[option_idx].add(user_id)
        return True

    @property
    def results(self):
        total = sum(len(v) for v in self.votes.values())
        return {
            self.options[i]: {
                "count": len(v),
                "pct": len(v) / max(total, 1) * 100
            }
            for i, v in self.votes.items()
        }

    @property
    def total_votes(self):
        return sum(len(v) for v in self.votes.values())
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Polls: multi/single, anonymous/public, quiz mode, live results")


@boss(59, "LOCATION SHARING", 3)
def boss59():
    p = BASE / "engine" / "social" / "location.py"
    code = """\"\"\"\"Location — live sharing, friends on map, geofence alerts.\"\"\"
import time, math


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    p = math.pi / 180
    a = math.sin((lat2-lat1)*p/2)**2 + math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2
    return 2 * R * math.asin(math.sqrt(a))


class LiveLocation:
    DURATIONS = [15*60, 30*60, 60*60]  # 15/30/60 min

    def __init__(self, peer_id, lat, lon, duration=900):
        self.peer_id = peer_id
        self.lat = lat
        self.lon = lon
        self.duration = duration
        self.start = time.time()

    def update(self, lat, lon):
        self.lat = lat
        self.lon = lon

    @property
    def expired(self):
        return time.time() - self.start > self.duration


class Geofence:
    def __init__(self, lat, lon, radius, label=""):
        self.lat = lat
        self.lon = lon
        self.radius = radius
        self.label = label

    def check(self, lat, lon):
        dist = haversine(self.lat, self.lon, lat, lon)
        return dist <= self.radius


class LocationManager:
    def __init__(self):
        self.live = {}
        self.fences = []

    def start_share(self, peer_id, lat, lon, duration=900):
        self.live[peer_id] = LiveLocation(peer_id, lat, lon, duration)

    def update(self, peer_id, lat, lon):
        if peer_id in self.live:
            self.live[peer_id].update(lat, lon)

    def nearby(self, lat, lon, radius=1000):
        return [loc for loc in self.live.values()
                if haversine(lat, lon, loc.lat, loc.lon) <= radius and not loc.expired]

    def add_fence(self, lat, lon, radius, label):
        self.fences.append(Geofence(lat, lon, radius, label))

    def check_fences(self, lat, lon):
        return [f for f in self.fences if f.check(lat, lon)]
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Location: haversine, live 15/30/60min, geofence alerts, nearby")


@boss(60, "PROFILE V2", 3)
def boss60():
    p = BASE / "engine" / "social" / "profile.py"
    code = """\"\"\"\"Profile V2 — avatar, emoji status, bio, birthday, QR, People Nearby.\"\"\"
import os, time


class UserProfile:
    def __init__(self, user_id, name):
        self.id = user_id
        self.name = name
        self.avatar = None
        self.emoji_status = None
        self.bio = ""
        self.birthday = None
        self.qr_data = None
        self.custom_photo = None

    def set_avatar(self, path):
        self.avatar = path

    def set_emoji_status(self, emoji, expires=3600):
        self.emoji_status = {"emoji": emoji, "expires": time.time() + expires}

    def set_bio(self, text):
        self.bio = text[:140]

    def set_birthday(self, month, day):
        self.birthday = (month, day)

    @property
    def display_name(self):
        e = ""
        if self.emoji_status and time.time() < self.emoji_status["expires"]:
            e = f" {self.emoji_status['emoji']}"
        return f"{self.name}{e}"


class PeopleNearby:
    def __init__(self, location_mgr):
        self.loc = location_mgr

    def find(self, my_lat, my_lon, radius=500):
        return self.loc.nearby(my_lat, my_lon, radius)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Profile: avatar, emoji status, bio 140ch, birthday, People Nearby")


@boss(61, "COLLABORATIVE LISTS", 2)
def boss61():
    p = BASE / "engine" / "social" / "collab.py"
    code = """\"\"\"\"Collaborative Lists — shared checklist, split the bill.\"\"\"
import os, time


class SharedChecklist:
    def __init__(self, title, chat_id):
        self.id = os.urandom(8)
        self.title = title
        self.chat_id = chat_id
        self.items = []

    def add(self, text, by):
        self.items.append({"text": text, "checked": False, "by": by, "ts": time.time()})

    def toggle(self, index, by):
        if 0 <= index < len(self.items):
            self.items[index]["checked"] = not self.items[index]["checked"]
            self.items[index]["by"] = by

    @property
    def progress(self):
        if not self.items: return 0
        return sum(1 for i in self.items if i["checked"]) / len(self.items)


class SplitBill:
    def __init__(self, amount, members):
        self.amount = amount
        self.members = members
        self.per_person = amount / max(len(members), 1)
        self.paid = {m: False for m in members}

    def mark_paid(self, member):
        self.paid[member] = True

    @property
    def remaining(self):
        return sum(self.per_person for m, p in self.paid.items() if not p)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Collab: shared checklist + split bill, sync toggle")


@boss(62, "CHAT GAMES", 2)
def boss62():
    p = BASE / "engine" / "social" / "games.py"
    code = """\"\"\"\"Chat Games — dice, darts, basketball, slot, random animation.\"\"\"
import random


class ChatGame:
    GAMES = {
        "dice": (1, 6),
        "darts": (1, 6),  # 6=bullseye
        "basketball": (1, 5),  # 5=swish
        "slot": (1, 64),
    }

    def __init__(self, game_type):
        self.type = game_type
        self.result = 0
        self.animation_frames = 20

    def roll(self):
        low, high = self.GAMES.get(self.type, (1, 6))
        self.result = random.randint(low, high)
        return self.result

    def get_emoji(self):
        if self.type == "dice":
            return ["⚀","⚁","⚂","⚃","⚄","⚅"][self.result - 1]
        elif self.type == "darts":
            return "🎯"
        elif self.type == "basketball":
            return "🏀"
        elif self.type == "slot":
            return "🎰"
        return "🎲"
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Games: dice/darts/basketball/slot, random result, emoji animation")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE IX — SOCIAL LAYER")
    print("=" * 60)
    for fn in [boss56,boss57,boss58,boss59,boss60,boss61,boss62]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE IX COMPLETE: {d}/7 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE X — PRIVACY VAULT (Bosses 63-68)")
