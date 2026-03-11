"""
engine/bots/api.py — BOSS 47-51: Bot API + Inline Keyboards + Callbacks + Webhooks + Commands
"""
import os, time, json, hashlib

class Bot:
    def __init__(self, bot_id, username, token, owner):
        self.bot_id = bot_id
        self.username = username
        self.token = token
        self.owner = owner
        self.commands = []
        self.webhook_url = None

class InlineKeyboard:
    def __init__(self, rows=None):
        self.rows = rows or []

    def add_row(self, buttons):
        self.rows.append(buttons)
        return self

    def to_json(self):
        return json.dumps({'inline_keyboard': self.rows})

    @classmethod
    def from_json(cls, data):
        d = json.loads(data) if isinstance(data, str) else data
        return cls(rows=d.get('inline_keyboard', []))

class BotManager:
    T_CALLBACK = 112

    def __init__(self, db, net=None):
        self.db = db
        self.net = net
        self._update_queues = {}

    # BOSS 47: BridFather — create bot
    def create_bot(self, username, owner):
        bot_id = os.urandom(8)
        token = hashlib.sha256(bot_id + os.urandom(16)).hexdigest()[:48]
        self.db.execute(
            "INSERT INTO bots(id,username,token,owner) VALUES(?,?,?,?)",
            (bot_id, username, token, owner))
        return Bot(bot_id, username, token, owner)

    def get_bot(self, token):
        r = self.db.query(
            "SELECT id,username,token,owner FROM bots WHERE token=?", (token,))
        if not r:
            return None
        return Bot(r[0][0], r[0][1], r[0][2], r[0][3])

    # BOSS 48: Inline keyboards
    def send_message(self, bot_token, peer, text, keyboard=None):
        bot = self.get_bot(bot_token)
        if not bot:
            raise ValueError("Invalid token")
        payload = {'text': text, 'from': bot.bot_id.hex()}
        if keyboard:
            payload['reply_markup'] = keyboard.to_json()
        if self.net:
            self.net.send_raw(peer, json.dumps(payload).encode())
        return payload

    # BOSS 49: Callback queries
    def handle_callback(self, bot_token, callback_data, from_uid, mid):
        bot = self.get_bot(bot_token)
        if not bot:
            return None
        update = {
            'type': 'callback_query',
            'from': from_uid.hex() if isinstance(from_uid, bytes) else from_uid,
            'data': callback_data,
            'message_id': mid.hex() if isinstance(mid, bytes) else mid,
        }
        q = self._update_queues.setdefault(bot_token, [])
        q.append(update)
        return update

    # BOSS 50: Long polling + webhooks
    def get_updates(self, bot_token, offset=0, timeout=0):
        q = self._update_queues.get(bot_token, [])
        updates = q[offset:]
        return updates

    def set_webhook(self, bot_token, url):
        bot = self.get_bot(bot_token)
        if not bot:
            raise ValueError("Invalid token")
        self.db.execute(
            "UPDATE bots SET webhook=? WHERE token=?", (url, bot_token))

    async def deliver_webhook(self, bot_token, update):
        r = self.db.query("SELECT webhook FROM bots WHERE token=?", (bot_token,))
        if not r or not r[0][0]:
            return False
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5) as c:
                await c.post(r[0][0], json=update)
            return True
        except Exception:
            return False

    # BOSS 51: Bot commands
    def set_commands(self, bot_token, commands):
        bot = self.get_bot(bot_token)
        if not bot:
            raise ValueError("Invalid token")
        self.db.execute(
            "UPDATE bots SET commands=? WHERE token=?",
            (json.dumps(commands), bot_token))

    def get_commands(self, bot_token):
        r = self.db.query("SELECT commands FROM bots WHERE token=?", (bot_token,))
        if r and r[0][0]:
            return json.loads(r[0][0])
        return []