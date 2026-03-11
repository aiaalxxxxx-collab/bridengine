"""
engine/media/stickers.py — BOSS 15: Sticker packs system
"""
import os, json

class StickerPack:
    def __init__(self, pack_id, name, creator=None):
        self.pack_id = pack_id
        self.name = name
        self.creator = creator
        self.stickers = []

class Sticker:
    def __init__(self, sticker_id, pack_id, emoji, path):
        self.sticker_id = sticker_id
        self.pack_id = pack_id
        self.emoji = emoji
        self.path = path  # .webp file

class StickerManager:
    T_STICKER = 90

    def __init__(self, db):
        self.db = db

    def create_pack(self, name, creator):
        pack_id = os.urandom(8)
        self.db.execute(
            "INSERT INTO stickerpacks(id, name, creator) VALUES(?,?,?)",
            (pack_id, name, creator)
        )
        return StickerPack(pack_id, name, creator)

    def add_sticker(self, pack_id, emoji, path):
        sid = os.urandom(8)
        self.db.execute(
            "INSERT INTO stickers(id, packid, emoji, path) VALUES(?,?,?,?)",
            (sid, pack_id, emoji, path)
        )
        return Sticker(sid, pack_id, emoji, path)

    def get_packs(self):
        rows = self.db.query("SELECT id, name, creator FROM stickerpacks")
        return [StickerPack(r[0], r[1], r[2]) for r in rows]

    def get_stickers(self, pack_id):
        rows = self.db.query(
            "SELECT id, packid, emoji, path FROM stickers WHERE packid=?",
            (pack_id,)
        )
        return [Sticker(r[0], r[1], r[2], r[3]) for r in rows]

    def search_by_emoji(self, emoji):
        rows = self.db.query(
            "SELECT id, packid, emoji, path FROM stickers WHERE emoji=?",
            (emoji,)
        )
        return [Sticker(r[0], r[1], r[2], r[3]) for r in rows]

    def delete_pack(self, pack_id):
        self.db.execute("DELETE FROM stickers WHERE packid=?", (pack_id,))
        self.db.execute("DELETE FROM stickerpacks WHERE id=?", (pack_id,))