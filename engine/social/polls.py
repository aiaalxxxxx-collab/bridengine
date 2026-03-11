""""Polls — create, vote, real-time results, anonymous/public, quiz."""
import os, time


class Poll:
    def __init__(self, question, options, multi=False, anonymous=True, quiz=False, correct=None):
        self.id = os.urandom(8)
        self.question = question
        self.options = options
        self.multi = multi
        self.anonymous = anonymous
        self.quiz = quiz
        self.correct = correct
        self.votes = {i: set() for i in range(len(options))}
        self.ts = time.time()

    def vote(self, user_id, option_idx):
        if option_idx < 0 or option_idx >= len(self.options):
            return False
        if not self.multi:
            for v in self.votes.values():
                v.discard(user_id)
        self.votes[option_idx].add(user_id)
        return True

    @property
    def results(self):
        total = sum(len(v) for v in self.votes.values())
        return {
            self.options[i]: {
                "count": len(v),
                "pct": len(v) / max(total, 1) * 100
            }
            for i, v in self.votes.items()
        }

    @property
    def total_votes(self):
        return sum(len(v) for v in self.votes.values())
