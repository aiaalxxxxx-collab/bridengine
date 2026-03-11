""""Bookmarks + Tags — Saved Messages."""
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
