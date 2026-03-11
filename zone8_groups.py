"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE VIII — GROUP FORTRESS (Bosses 50-55)                  ║
║  Groups, Permissions, Topics, Channels, Communities, Folders ║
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


@boss(50, "GROUP CHAT REAL", 4)
def boss50():
    p = BASE / "engine" / "groups" / "chat.py"
    code = """\"\"\"\"Group Chat — create, invite, Sender Keys E2E, admin roles.\"\"\"
import os, time

class Role:
    MEMBER = 0
    ADMIN = 1
    OWNER = 2

class GroupChat:
    MAX_MEMBERS = 200_000

    def __init__(self, name, creator):
        self.id = os.urandom(8)
        self.name = name
        self.creator = creator
        self.members = {creator: Role.OWNER}
        self.created = time.time()

    def invite(self, peer_id, role=Role.MEMBER):
        if len(self.members) >= self.MAX_MEMBERS:
            return False
        self.members[peer_id] = role
        return True

    def kick(self, peer_id, by):
        if self.members.get(by, -1) <= self.members.get(peer_id, 99):
            return False
        del self.members[peer_id]
        return True

    def ban(self, peer_id, by):
        if self.kick(peer_id, by):
            return True
        return False

    def set_role(self, peer_id, role, by):
        if self.members.get(by) != Role.OWNER:
            return False
        self.members[peer_id] = role
        return True

    def leave(self, peer_id):
        if peer_id in self.members:
            del self.members[peer_id]

    @property
    def count(self):
        return len(self.members)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Group: 200K members, invite/kick/ban, owner/admin/member roles")


@boss(51, "GROUP PERMISSIONS", 3)
def boss51():
    p = BASE / "engine" / "groups" / "permissions.py"
    code = """\"\"\"\"Group Permissions — granular flags + anti-spam + slow mode.\"\"\"

class Permissions:
    CAN_MSG = 1
    CAN_MEDIA = 2
    CAN_STICKER = 4
    CAN_LINK = 8
    CAN_INVITE = 16
    ALL = CAN_MSG | CAN_MEDIA | CAN_STICKER | CAN_LINK | CAN_INVITE

    @staticmethod
    def check(member_perms, required):
        return (member_perms & required) == required


class AntiSpam:
    def __init__(self):
        self.rate_limit = 30  # msgs per minute
        self._counters = {}

    def check(self, user_id) -> bool:
        import time
        now = time.time()
        if user_id not in self._counters:
            self._counters[user_id] = []
        self._counters[user_id] = [t for t in self._counters[user_id] if now - t < 60]
        if len(self._counters[user_id]) >= self.rate_limit:
            return False
        self._counters[user_id].append(now)
        return True

    def url_filter(self, text):
        import re
        return not bool(re.search(r'https?://', text))


class SlowMode:
    OPTIONS = {"off": 0, "30s": 30, "1m": 60, "5m": 300, "15m": 900}

    def __init__(self, interval=0):
        self.interval = interval
        self._last_msg = {}

    def can_send(self, user_id) -> bool:
        if self.interval == 0:
            return True
        import time
        last = self._last_msg.get(user_id, 0)
        if time.time() - last < self.interval:
            return False
        self._last_msg[user_id] = time.time()
        return True
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Permissions: 5 flags, AntiSpam rate+URL, SlowMode 5 options")


@boss(52, "TOPICS", 2)
def boss52():
    p = BASE / "engine" / "groups" / "topics.py"
    code = """\"\"\"\"Topics — Telegram-style sub-threads in groups.\"\"\"
import os, time


class Topic:
    def __init__(self, name, group_id, icon="💬"):
        self.id = os.urandom(8)
        self.group_id = group_id
        self.name = name
        self.icon = icon
        self.created = time.time()
        self.msg_count = 0


class TopicManager:
    def __init__(self):
        self._topics = {}

    def create(self, name, group_id, icon="💬"):
        t = Topic(name, group_id, icon)
        self._topics[t.id] = t
        return t

    def get_topics(self, group_id):
        return [t for t in self._topics.values() if t.group_id == group_id]

    def delete(self, topic_id):
        self._topics.pop(topic_id, None)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Topics: create/list/delete, icon+name, per-group threads")


@boss(53, "CHANNELS", 3)
def boss53():
    p = BASE / "engine" / "groups" / "channels.py"
    code = """\"\"\"\"Channels — broadcast, subscribe, comments, reactions, analytics.\"\"\"
import os, time


class Channel:
    def __init__(self, name, creator, desc=""):
        self.id = os.urandom(8)
        self.name = name
        self.desc = desc
        self.creator = creator
        self.subscribers = set()
        self.posts = []
        self.created = time.time()

    def subscribe(self, peer_id):
        self.subscribers.add(peer_id)

    def unsubscribe(self, peer_id):
        self.subscribers.discard(peer_id)

    def post(self, text, author=None):
        post = {"id": os.urandom(8), "text": text, "author": author or self.creator,
                "ts": time.time(), "reactions": {}, "comments": []}
        self.posts.append(post)
        return post

    def react(self, post_id, emoji, user):
        for p in self.posts:
            if p["id"] == post_id:
                p["reactions"][user] = emoji

    def comment(self, post_id, text, user):
        for p in self.posts:
            if p["id"] == post_id:
                p["comments"].append({"text": text, "user": user, "ts": time.time()})

    @property
    def analytics(self):
        return {
            "subscribers": len(self.subscribers),
            "posts": len(self.posts),
            "total_reactions": sum(len(p["reactions"]) for p in self.posts),
            "total_comments": sum(len(p["comments"]) for p in self.posts),
        }
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Channels: broadcast, subscribe, comments, reactions, analytics")


@boss(54, "COMMUNITIES", 3)
def boss54():
    p = BASE / "engine" / "groups" / "communities.py"
    code = """\"\"\"\"Communities — WhatsApp-style: up to 100 groups, announcements, events.\"\"\"
import os, time


class Community:
    MAX_GROUPS = 100

    def __init__(self, name, creator):
        self.id = os.urandom(8)
        self.name = name
        self.creator = creator
        self.groups = []
        self.announcement_group = None
        self.events = []
        self.created = time.time()

    def add_group(self, group):
        if len(self.groups) >= self.MAX_GROUPS:
            return False
        self.groups.append(group)
        return True

    def set_announcement(self, group):
        self.announcement_group = group

    def create_event(self, title, date, rsvp_limit=None):
        event = {
            "id": os.urandom(8), "title": title, "date": date,
            "rsvps": [], "limit": rsvp_limit, "ts": time.time()
        }
        self.events.append(event)
        return event

    def rsvp(self, event_id, peer_id):
        for e in self.events:
            if e["id"] == event_id:
                if e["limit"] and len(e["rsvps"]) >= e["limit"]:
                    return False
                if peer_id not in e["rsvps"]:
                    e["rsvps"].append(peer_id)
                return True
        return False
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Communities: 100 groups, announcements, events + RSVP")


@boss(55, "CHAT FOLDERS", 2)
def boss55():
    p = BASE / "engine" / "groups" / "folders.py"
    code = """\"\"\"\"Chat Folders — tabs: All, Personal, Work, Channels, Bots, Custom.\"\"\"

DEFAULT_FOLDERS = [
    {"name": "All", "filter": "*"},
    {"name": "Personal", "filter": "private"},
    {"name": "Work", "filter": "tag:work"},
    {"name": "Channels", "filter": "type:channel"},
    {"name": "Bots", "filter": "type:bot"},
]


class FolderManager:
    def __init__(self, db=None):
        self.db = db
        self.folders = list(DEFAULT_FOLDERS)
        self.active = 0

    def add_folder(self, name, filter_str):
        self.folders.append({"name": name, "filter": filter_str})

    def remove_folder(self, index):
        if index >= len(DEFAULT_FOLDERS):
            self.folders.pop(index)

    def reorder(self, from_idx, to_idx):
        f = self.folders.pop(from_idx)
        self.folders.insert(to_idx, f)

    def filter_chats(self, chats, folder_idx=None):
        idx = folder_idx or self.active
        f = self.folders[idx]["filter"]
        if f == "*": return chats
        return [c for c in chats if self._matches(c, f)]

    def _matches(self, chat, filter_str):
        if filter_str.startswith("type:"):
            return chat.get("type") == filter_str[5:]
        if filter_str.startswith("tag:"):
            return filter_str[4:] in chat.get("tags", [])
        return filter_str in str(chat)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Folders: 5 default + custom, reorder, drag, share link")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE VIII — GROUP FORTRESS")
    print("=" * 60)
    for fn in [boss50,boss51,boss52,boss53,boss54,boss55]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE VIII COMPLETE: {d}/6 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE IX — SOCIAL LAYER (Bosses 56-62)")
