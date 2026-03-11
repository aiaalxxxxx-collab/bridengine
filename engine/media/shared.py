""""Shared Media — tabs: Photos, Files, Links, Voice, Music."""


class SharedMedia:
    TABS = ["Photos", "Files", "Links", "Voice", "Music"]

    def __init__(self, db=None):
        self.db = db
        self.active_tab = "Photos"

    def get_photos(self, chat_id, limit=50):
        if not self.db: return []
        return self.db.conn.execute(
            "SELECT * FROM messages WHERE chat_id=? AND type IN (10,11) ORDER BY ts DESC LIMIT ?",
            (chat_id, limit)).fetchall()

    def get_files(self, chat_id, limit=50):
        if not self.db: return []
        return self.db.conn.execute(
            "SELECT * FROM files WHERE id IN (SELECT payload FROM messages WHERE chat_id=?) LIMIT ?",
            (chat_id, limit)).fetchall()

    def get_links(self, chat_id, limit=50):
        if not self.db: return []
        rows = self.db.conn.execute(
            "SELECT * FROM messages WHERE chat_id=? AND type=1 ORDER BY ts DESC",
            (chat_id,)).fetchall()
        # Filter messages containing URLs
        import re
        links = []
        for r in rows:
            text = r[4].decode("utf-8", errors="replace") if isinstance(r[4], bytes) else str(r[4])
            urls = re.findall(r'https?://[^\s]+', text)
            if urls:
                links.extend(urls)
        return links[:limit]

    def toggle_view(self):
        # Grid ↔ Calendar
        pass
