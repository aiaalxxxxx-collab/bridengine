"""
BridEngine Feature #76 — Interactive Polls 2.0
Anonymous voting, quizzes, betting, multi-round.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class PollType(Enum):
    STANDARD = "standard"
    QUIZ = "quiz"
    RANKED = "ranked"
    BET = "bet"

@dataclass
class PollOption:
    option_id: str
    text: str
    votes: int = 0
    is_correct: bool = False

@dataclass
class Poll:
    poll_id: str
    creator: str
    question: str
    options: List[PollOption]
    poll_type: PollType = PollType.STANDARD
    anonymous: bool = False
    multi_choice: bool = False
    closed: bool = False
    voters: Dict[str, List[str]] = field(default_factory=dict)
    created: float = field(default_factory=time.time)
    expires: float = 0.0
    bet_pool: float = 0.0

class PollsManager:
    def __init__(self):
        self._polls: Dict[str, Poll] = {}
        self._counter = 0

    @property
    def poll_count(self) -> int:
        return len(self._polls)

    def create(self, creator: str, question: str, options: List[str],
               poll_type: PollType = PollType.STANDARD, anonymous: bool = False,
               multi_choice: bool = False, correct_idx: int = -1,
               ttl_hours: float = 0) -> Poll:
        self._counter += 1
        pid = hashlib.sha256(f"poll:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        opts = []
        for i, text in enumerate(options):
            oid = f"opt_{i}"
            opts.append(PollOption(option_id=oid, text=text, is_correct=(i == correct_idx)))
        expires = time.time() + ttl_hours * 3600 if ttl_hours > 0 else 0
        poll = Poll(poll_id=pid, creator=creator, question=question, options=opts,
                    poll_type=poll_type, anonymous=anonymous, multi_choice=multi_choice, expires=expires)
        self._polls[pid] = poll
        return poll

    def vote(self, poll_id: str, user_id: str, option_ids: List[str]) -> bool:
        poll = self._polls.get(poll_id)
        if not poll or poll.closed:
            return False
        if user_id in poll.voters and not poll.multi_choice:
            return False
        valid_ids = {o.option_id for o in poll.options}
        if not all(oid in valid_ids for oid in option_ids):
            return False
        if not poll.multi_choice and len(option_ids) > 1:
            return False
        poll.voters[user_id] = option_ids
        for opt in poll.options:
            if opt.option_id in option_ids:
                opt.votes += 1
        return True

    def close(self, poll_id: str) -> bool:
        poll = self._polls.get(poll_id)
        if poll and not poll.closed:
            poll.closed = True
            return True
        return False

    def get_results(self, poll_id: str) -> Optional[Dict]:
        poll = self._polls.get(poll_id)
        if not poll: return None
        total = sum(o.votes for o in poll.options)
        results = []
        for o in poll.options:
            pct = (o.votes / total * 100) if total > 0 else 0
            results.append({"option": o.text, "votes": o.votes, "pct": round(pct, 1)})
        return {"question": poll.question, "total_votes": total, "results": results}

    def get_quiz_score(self, poll_id: str, user_id: str) -> Optional[bool]:
        poll = self._polls.get(poll_id)
        if not poll or poll.poll_type != PollType.QUIZ:
            return None
        user_votes = poll.voters.get(user_id, [])
        correct = [o.option_id for o in poll.options if o.is_correct]
        return any(v in correct for v in user_votes)

    def get_poll(self, poll_id: str) -> Optional[Poll]:
        return self._polls.get(poll_id)

    def voter_count(self, poll_id: str) -> int:
        poll = self._polls.get(poll_id)
        return len(poll.voters) if poll else 0

    def is_anonymous(self, poll_id: str) -> bool:
        poll = self._polls.get(poll_id)
        return poll.anonymous if poll else False

    def stats(self) -> dict:
        total_votes = sum(len(p.voters) for p in self._polls.values())
        return {'polls': self.poll_count, 'total_votes': total_votes}
