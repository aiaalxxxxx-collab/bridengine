"""
engine/social/mentions.py — BOSS 36-37: @mentions + #hashtags
"""
import re

MENTION_RE = re.compile(r'@(\w{3,32})')
HASHTAG_RE = re.compile(r'#(\w{2,50})')

class MentionParser:
    @staticmethod
    def parse_mentions(text):
        return MENTION_RE.findall(text)

    @staticmethod
    def parse_hashtags(text):
        return HASHTAG_RE.findall(text)

    @staticmethod
    def parse_all(text):
        return {
            'mentions': MENTION_RE.findall(text),
            'hashtags': HASHTAG_RE.findall(text),
        }

class MentionManager:
    def __init__(self, db):
        self.db = db

    def save_mentions(self, mid, text):
        for username in MentionParser.parse_mentions(text):
            self.db.execute(
                "INSERT OR IGNORE INTO mentions(mid,username) VALUES(?,?)",
                (mid, username))

    def save_hashtags(self, mid, text):
        for tag in MentionParser.parse_hashtags(text):
            self.db.execute(
                "INSERT OR IGNORE INTO hashtags(mid,tag) VALUES(?,?)",
                (mid, tag))

    def get_mentions_for_user(self, username):
        return self.db.query(
            "SELECT mid FROM mentions WHERE username=?", (username,))

    def search_hashtag(self, tag):
        return self.db.query(
            "SELECT mid FROM hashtags WHERE tag=?", (tag,))

    def autocomplete(self, prefix, limit=10):
        return [r[0] for r in self.db.query(
            "SELECT DISTINCT username FROM mentions WHERE username LIKE ? LIMIT ?",
            (prefix + '%', limit))]