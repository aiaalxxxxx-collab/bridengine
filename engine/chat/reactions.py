"""
engine/chat/reactions.py — BOSS 5: Reaction system
"""

EMOJI_SET = ['👍','❤️','😂','😮','😢','🔥']

class ReactionManager:
    def __init__(self, db, net=None):
        self.db = db
        self.net = net

    def toggle(self, mid, uid, emoji):
        if emoji not in EMOJI_SET:
            raise ValueError(f"Unsupported: {emoji}")
        existing = self.db.get_reaction(mid, uid, emoji)
        if existing:
            self.db.remove_reaction(mid, uid, emoji)
            action = 'remove'
        else:
            self.db.add_reaction(mid, uid, emoji)
            action = 'add'
        if self.net:
            self.net.send_reaction(mid, emoji, action)
        return action

    def get_summary(self, mid):
        """Returns {emoji: count} dict"""
        reactions = self.db.get_reactions(mid)
        summary = {}
        for r in reactions:
            e = r['emoji']
            summary[e] = summary.get(e, 0) + 1
        return summary

    def get_reactors(self, mid, emoji):
        """Returns list of uids who reacted with this emoji"""
        return self.db.get_reactors(mid, emoji)