"""BridEngine Polls — multi-choice, anonymous, quiz."""
import uuid, time, logging
from typing import Dict, List, Set, Optional

log = logging.getLogger("chat.polls")

class Poll:
    def __init__(self, question: str, options: List[str], **kw):
        self.id = uuid.uuid4().bytes
        self.question = question
        self.options = options
        self.votes: Dict[int, Set[bytes]] = {i: set() for i in range(len(options))}
        self.multi = kw.get("multi", False)
        self.anonymous = kw.get("anonymous", False)
        self.quiz_answer: Optional[int] = kw.get("quiz_answer")
        self.closed = False
        self.ts = int(time.time())

    def vote(self, uid: bytes, option_idx: int) -> bool:
        if self.closed or option_idx >= len(self.options):
            return False
        if not self.multi:
            for s in self.votes.values():
                s.discard(uid)
        self.votes[option_idx].add(uid)
        return True

    def unvote(self, uid: bytes, option_idx: int):
        self.votes.get(option_idx, set()).discard(uid)

    def close(self):
        self.closed = True

    @property
    def results(self) -> List[Dict]:
        total = sum(len(v) for v in self.votes.values())
        return [
            {"option": self.options[i], "count": len(self.votes[i]),
             "percent": len(self.votes[i]) / max(total, 1) * 100}
            for i in range(len(self.options))
        ]

    @property
    def is_quiz(self) -> bool:
        return self.quiz_answer is not None

    def check_answer(self, uid: bytes) -> Optional[bool]:
        if self.quiz_answer is None:
            return None
        return uid in self.votes.get(self.quiz_answer, set())

class PollManager:
    def __init__(self, db):
        self.db = db
        self.polls: Dict[bytes, Poll] = {}

    def create(self, question: str, options: List[str], **kw) -> Poll:
        p = Poll(question, options, **kw)
        self.polls[p.id] = p
        return p
