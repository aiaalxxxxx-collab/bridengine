"""
BridEngine Feature #81 — Message Reactions with Custom Emoji
Upload any image as reaction. No limits.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class CustomEmoji:
    emoji_id: str
    name: str
    creator: str
    image_data: bytes = b""
    animated: bool = False
    created: float = field(default_factory=time.time)

@dataclass
class Reaction:
    emoji_id: str
    user_id: str
    message_id: str
    timestamp: float = field(default_factory=time.time)

class ReactionManager:
    def __init__(self):
        self._emojis: Dict[str, CustomEmoji] = {}
        self._reactions: Dict[str, List[Reaction]] = {}
        self._counter = 0

    @property
    def emoji_count(self) -> int:
        return len(self._emojis)

    def upload_emoji(self, name: str, creator: str, image_data: bytes = b"img",
                     animated: bool = False) -> CustomEmoji:
        self._counter += 1
        eid = hashlib.sha256(f"emoji:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        emoji = CustomEmoji(emoji_id=eid, name=name, creator=creator,
                            image_data=image_data, animated=animated)
        self._emojis[eid] = emoji
        return emoji

    def react(self, message_id: str, user_id: str, emoji_id: str) -> bool:
        if emoji_id not in self._emojis:
            return False
        if message_id not in self._reactions:
            self._reactions[message_id] = []
        for r in self._reactions[message_id]:
            if r.user_id == user_id and r.emoji_id == emoji_id:
                return False
        self._reactions[message_id].append(Reaction(emoji_id, user_id, message_id))
        return True

    def unreact(self, message_id: str, user_id: str, emoji_id: str) -> bool:
        if message_id not in self._reactions:
            return False
        for i, r in enumerate(self._reactions[message_id]):
            if r.user_id == user_id and r.emoji_id == emoji_id:
                self._reactions[message_id].pop(i)
                return True
        return False

    def get_reactions(self, message_id: str) -> Dict[str, List[str]]:
        result = {}
        for r in self._reactions.get(message_id, []):
            if r.emoji_id not in result:
                result[r.emoji_id] = []
            result[r.emoji_id].append(r.user_id)
        return result

    def get_reaction_count(self, message_id: str) -> int:
        return len(self._reactions.get(message_id, []))

    def get_emoji(self, emoji_id: str) -> Optional[CustomEmoji]:
        return self._emojis.get(emoji_id)

    def search_emoji(self, query: str) -> List[CustomEmoji]:
        q = query.lower()
        return [e for e in self._emojis.values() if q in e.name.lower()]

    def delete_emoji(self, emoji_id: str) -> bool:
        if emoji_id in self._emojis:
            del self._emojis[emoji_id]
            return True
        return False

    def stats(self) -> dict:
        total_r = sum(len(v) for v in self._reactions.values())
        return {'emojis': self.emoji_count, 'reactions': total_r}
