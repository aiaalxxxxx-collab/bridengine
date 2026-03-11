"""engine/chat/search.py"""

class ChatSearch:
    def __init__(self, db):
        self.db = db
        self._ensure_fts()

    def _ensure_fts(self):
        try:
            self.db.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS msgfts USING fts5(text, peer)")
        except Exception:
            pass

    def index(self, mid, text, peer):
        try:
            peer_hex = peer.hex() if isinstance(peer, bytes) else str(peer)
            self.db.execute(
                "INSERT INTO msgfts(text, peer) VALUES(?,?)",
                (text, peer_hex))
        except Exception:
            pass

    def search(self, query, limit=50):
        try:
            return self.db.query(
                "SELECT text, peer FROM msgfts WHERE msgfts MATCH ? LIMIT ?",
                (query, limit))
        except Exception:
            return []

    def search_in_chat(self, query, peer, limit=50):
        peer_hex = peer.hex() if isinstance(peer, bytes) else str(peer)
        try:
            return self.db.query(
                "SELECT text FROM msgfts WHERE msgfts MATCH ? AND peer=? LIMIT ?",
                (query, peer_hex, limit))
        except Exception:
            return []