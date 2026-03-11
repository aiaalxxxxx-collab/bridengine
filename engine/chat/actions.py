""""Chat Actions — reactions, reply, edit, delete, forward, typing, read."""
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
