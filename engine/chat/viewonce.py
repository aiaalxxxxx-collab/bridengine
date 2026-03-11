"""
engine/chat/viewonce.py — BOSS 18: View-once messages
"""
import time

T_VIEWONCE = 93
VIEW_DURATION = 5  # seconds

class ViewOnceManager:
    def __init__(self, db):
        self.db = db

    def mark_as_viewonce(self, msg):
        msg.flags |= 64  # MsgFlag.VIEWONCE
        self.db.execute(
            "UPDATE messages SET viewonce=1 WHERE mid=?", (msg.mid,)
        )
        return msg

    def open_message(self, mid, viewer_uid):
        row = self.db.query(
            "SELECT viewonce, sender FROM messages WHERE mid=?", (mid,)
        )
        if not row:
            return None
        if not row[0][0]:  # not view-once
            return 'normal'
        # start timer — after VIEW_DURATION, auto-delete
        return 'viewonce'

    def expire(self, mid):
        self.db.execute("DELETE FROM messages WHERE mid=?", (mid,))

    def is_viewonce(self, mid):
        row = self.db.query(
            "SELECT viewonce FROM messages WHERE mid=?", (mid,)
        )
        return bool(row and row[0][0])