"""
╔══════════════════════════════════════════════════════════════╗
║  ZONE V — CHAT CORE (Bosses 31-37)                         ║
║  Send/Receive E2E, Reactions, Disappearing, Search,          ║
║  Bookmarks, Multi-select, Spoiler                            ║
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


@boss(31, "SEND/RECEIVE E2E", 5)
def boss31():
    p = BASE / "engine" / "chat" / "messaging.py"
    code = """\"\"\"\"E2E Messaging — type → encrypt → send → receive → decrypt → bubble.\"\"\"
import os, time, struct


class Message:
    def __init__(self, chat_id, sender, text, msg_type=1, reply_to=None):
        self.id = os.urandom(8)
        self.chat_id = chat_id
        self.sender = sender
        self.text = text
        self.type = msg_type
        self.ts = int(time.time())
        self.reply_to = reply_to
        self.edited = False
        self.read = False


class MessagingCore:
    def __init__(self, crypto=None, net=None, db=None, bus=None):
        self.crypto = crypto
        self.net = net
        self.db = db
        self.bus = bus

    def send(self, chat_id, text, reply_to=None):
        msg = Message(chat_id, b"me", text, reply_to=reply_to)

        # Encrypt
        payload = text.encode("utf-8")
        if self.crypto:
            payload = self.crypto.encrypt(payload)

        # Save locally
        if self.db:
            self.db.save_message(msg.id, chat_id, msg.sender, msg.type, payload, msg.ts)

        # Send over network
        if self.net:
            self.net.send(chat_id, payload)

        # Notify UI
        if self.bus:
            self.bus.emit("ui.message_sent", msg)

        return msg

    def on_receive(self, sender, data):
        # Decrypt
        if self.crypto:
            text = self.crypto.decrypt(data).decode("utf-8")
        else:
            text = data.decode("utf-8")

        msg = Message(sender, sender, text)

        if self.db:
            self.db.save_message(msg.id, sender, sender, 1, data, msg.ts)

        if self.bus:
            self.bus.emit("net.message_received", msg)

        return msg
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  E2E flow: type → encrypt → send → decrypt → bubble")


@boss(32, "REACTIONS REPLY EDIT DELETE", 6)
def boss32():
    p = BASE / "engine" / "chat" / "actions.py"
    code = """\"\"\"\"Chat Actions — reactions, reply, edit, delete, forward, typing, read.\"\"\"
import time

EMOJI_REACTIONS = ["👍", "❤️", "😂", "😮", "😢", "🔥"]


class ChatActions:
    def __init__(self, db=None, net=None, bus=None):
        self.db = db
        self.net = net
        self.bus = bus

    def react(self, msg_id, emoji):
        if emoji not in EMOJI_REACTIONS:
            return False
        if self.db:
            self.db.conn.execute(
                "INSERT OR REPLACE INTO reactions(msg_id, user_id, emoji) VALUES(?,?,?)",
                (msg_id, b"me", emoji))
            self.db.conn.commit()
        return True

    def reply(self, chat_id, text, reply_to_id):
        return {"action": "reply", "chat": chat_id, "text": text, "reply_to": reply_to_id}

    def edit(self, msg_id, new_text):
        if self.db:
            self.db.conn.execute(
                "UPDATE messages SET payload=?, edited=1 WHERE id=?",
                (new_text.encode(), msg_id))
            self.db.conn.commit()

    def delete(self, msg_id, for_all=False):
        if self.db:
            self.db.conn.execute("DELETE FROM messages WHERE id=?", (msg_id,))
            self.db.conn.commit()
        if for_all and self.net:
            self.net.broadcast_delete(msg_id)

    def forward(self, msg_id, to_chat):
        if self.db:
            row = self.db.conn.execute("SELECT * FROM messages WHERE id=?", (msg_id,)).fetchone()
            if row:
                return {"action": "forward", "msg": row, "to": to_chat}

    def send_typing(self, chat_id):
        if self.net:
            self.net.send_typing(chat_id)

    def send_read(self, chat_id, msg_id):
        if self.net:
            self.net.send_read(chat_id, msg_id)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  6 reactions, reply, edit, delete for-all, forward, typing, read")


@boss(33, "DISAPPEARING SCHEDULED SILENT", 3)
def boss33():
    p = BASE / "engine" / "chat" / "timed.py"
    code = """\"\"\"\"Timed Messages — disappearing (TTL), scheduled, silent.\"\"\"
import time, threading

TTL_OPTIONS = {
    "1min": 60, "5min": 300, "1h": 3600, "1d": 86400, "1w": 604800
}


class DisappearingManager:
    def __init__(self, db=None):
        self.db = db
        self._running = False

    def set_ttl(self, msg_id, seconds):
        if self.db:
            expires = int(time.time()) + seconds
            self.db.conn.execute("UPDATE messages SET ttl=? WHERE id=?", (expires, msg_id))
            self.db.conn.commit()

    def cleanup(self):
        now = int(time.time())
        if self.db:
            self.db.conn.execute("DELETE FROM messages WHERE ttl > 0 AND ttl < ?", (now,))
            self.db.conn.commit()

    def start_cleanup_loop(self, interval=10):
        self._running = True
        def loop():
            while self._running:
                self.cleanup()
                time.sleep(interval)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def stop(self):
        self._running = False


class ScheduledMessage:
    def __init__(self, chat_id, text, send_at):
        self.chat_id = chat_id
        self.text = text
        self.send_at = send_at

    @property
    def ready(self):
        return time.time() >= self.send_at


class SilentMessage:
    flag = 0x01  # no notification on recipient side
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Disappearing (5 TTLs), scheduled, silent flag")


@boss(34, "SEARCH FTS5", 2)
def boss34():
    p = BASE / "engine" / "chat" / "search.py"
    code = """\"\"\"\"Full-Text Search via FTS5.\"\"\"


class ChatSearch:
    def __init__(self, db=None):
        self.db = db

    def search(self, query, limit=50):
        if not self.db:
            return []
        try:
            return self.db.conn.execute(
                "SELECT * FROM messages_fts WHERE messages_fts MATCH ? LIMIT ?",
                (query, limit)).fetchall()
        except Exception:
            # Fallback LIKE
            return self.db.conn.execute(
                "SELECT * FROM messages WHERE payload LIKE ? LIMIT ?",
                (f"%{query}%".encode(), limit)).fetchall()

    def search_in_chat(self, chat_id, query, limit=50):
        if not self.db:
            return []
        return self.db.conn.execute(
            "SELECT * FROM messages WHERE chat_id=? AND payload LIKE ? LIMIT ?",
            (chat_id, f"%{query}%".encode(), limit)).fetchall()
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  FTS5 search + LIKE fallback + per-chat search")


@boss(35, "BOOKMARKS TAGS", 2)
def boss35():
    p = BASE / "engine" / "chat" / "bookmarks.py"
    code = """\"\"\"\"Bookmarks + Tags — Saved Messages.\"\"\"
import time

TAGS = ["saved", "important", "read_later", "work"]


class BookmarkManager:
    def __init__(self, db=None):
        self.db = db

    def add(self, msg_id, tag="saved"):
        if self.db:
            self.db.conn.execute(
                "INSERT OR REPLACE INTO bookmarks(msg_id, tag, ts) VALUES(?,?,?)",
                (msg_id, tag, int(time.time())))
            self.db.conn.commit()

    def remove(self, msg_id):
        if self.db:
            self.db.conn.execute("DELETE FROM bookmarks WHERE msg_id=?", (msg_id,))
            self.db.conn.commit()

    def get_by_tag(self, tag="saved"):
        if not self.db: return []
        return self.db.conn.execute(
            "SELECT * FROM bookmarks WHERE tag=? ORDER BY ts DESC", (tag,)).fetchall()

    def all_bookmarks(self):
        if not self.db: return []
        return self.db.conn.execute("SELECT * FROM bookmarks ORDER BY ts DESC").fetchall()
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Bookmarks: 4 tags (saved/important/read_later/work)")


@boss(36, "MULTI-SELECT", 2)
def boss36():
    p = BASE / "engine" / "chat" / "selection.py"
    code = """\"\"\"\"Multi-Select — long press → checkboxes → delete/forward/copy.\"\"\"


class MultiSelect:
    def __init__(self):
        self.active = False
        self.selected_ids = set()

    def toggle(self, msg_id):
        if msg_id in self.selected_ids:
            self.selected_ids.discard(msg_id)
        else:
            self.selected_ids.add(msg_id)
        self.active = len(self.selected_ids) > 0

    def select_all(self, msg_ids):
        self.selected_ids = set(msg_ids)
        self.active = True

    def clear(self):
        self.selected_ids.clear()
        self.active = False

    def delete_selected(self, db):
        for mid in self.selected_ids:
            db.conn.execute("DELETE FROM messages WHERE id=?", (mid,))
        db.conn.commit()
        count = len(self.selected_ids)
        self.clear()
        return count

    def copy_selected(self, db):
        texts = []
        for mid in self.selected_ids:
            row = db.conn.execute("SELECT payload FROM messages WHERE id=?", (mid,)).fetchone()
            if row:
                texts.append(row[0].decode("utf-8", errors="replace"))
        return "\n".join(texts)

    @property
    def count(self):
        return len(self.selected_ids)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Multi-select: toggle, select all, delete/forward/copy batch")


@boss(37, "SPOILER SLOW REVEAL", 2)
def boss37():
    p = BASE / "engine" / "chat" / "effects.py"
    code = """\"\"\"\"Message Effects — spoiler blur, slow reveal typewriter.\"\"\"
import time


class SpoilerText:
    def __init__(self, text):
        self.text = text
        self.revealed = False

    def tap(self):
        self.revealed = True

    @property
    def display(self):
        if self.revealed:
            return self.text
        return "█" * len(self.text)


class SlowReveal:
    def __init__(self, text, chars_per_sec=20):
        self.text = text
        self.speed = chars_per_sec
        self._start = time.time()

    @property
    def display(self):
        elapsed = time.time() - self._start
        chars = int(elapsed * self.speed)
        return self.text[:chars]

    @property
    def complete(self):
        elapsed = time.time() - self._start
        return int(elapsed * self.speed) >= len(self.text)
"""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print("  Spoiler: blur tap-reveal, slow reveal typewriter")


if __name__ == "__main__":
    print("=" * 60)
    print("⚔️  ZONE V — CHAT CORE")
    print("=" * 60)
    for fn in [boss31,boss32,boss33,boss34,boss35,boss36,boss37]:
        fn()
    print("\n" + "=" * 60)
    d = sum(1 for _,_,s in results if "✅" in s)
    print(f"\n🏆 ZONE V COMPLETE: {d}/7 bosses defeated")
    for n,nm,st in results:
        print(f"  Boss {n:2d}: {nm:30s} {st}")
    print(f"\n⏭️  Next: ZONE VI — MEDIA PIPELINE (Bosses 38-44)")
