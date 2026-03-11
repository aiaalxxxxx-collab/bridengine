"""
BridEngine Feature #84 — Digital Business Card
Share contact via QR/NFC. One tap.
"""
import time, hashlib, os, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class BusinessCard:
    card_id: str
    owner: str
    name: str
    title: str = ""
    company: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    socials: Dict[str, str] = field(default_factory=dict)
    crypto_addresses: Dict[str, str] = field(default_factory=dict)
    created: float = field(default_factory=time.time)
    views: int = 0

class BusinessCardManager:
    def __init__(self):
        self._cards: Dict[str, BusinessCard] = {}
        self._user_cards: Dict[str, str] = {}
        self._shared: List[Dict] = []
        self._counter = 0

    @property
    def card_count(self) -> int:
        return len(self._cards)

    def create(self, owner: str, name: str, title: str = "", company: str = "",
               email: str = "", phone: str = "", website: str = "") -> BusinessCard:
        self._counter += 1
        cid = hashlib.sha256(f"card:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        card = BusinessCard(card_id=cid, owner=owner, name=name, title=title,
                            company=company, email=email, phone=phone, website=website)
        self._cards[cid] = card
        self._user_cards[owner] = cid
        return card

    def update(self, card_id: str, **kwargs) -> bool:
        c = self._cards.get(card_id)
        if not c:
            return False
        for k, v in kwargs.items():
            if hasattr(c, k):
                setattr(c, k, v)
        return True

    def get_card(self, card_id: str) -> Optional[BusinessCard]:
        return self._cards.get(card_id)

    def get_user_card(self, owner: str) -> Optional[BusinessCard]:
        cid = self._user_cards.get(owner)
        return self._cards.get(cid) if cid else None

    def generate_qr_data(self, card_id: str) -> Optional[str]:
        c = self._cards.get(card_id)
        if not c:
            return None
        return json.dumps({"id": c.card_id, "name": c.name, "title": c.title,
                           "company": c.company, "email": c.email, "phone": c.phone})

    def share(self, card_id: str, to_user: str) -> bool:
        c = self._cards.get(card_id)
        if not c:
            return False
        c.views += 1
        self._shared.append({"card": card_id, "to": to_user, "ts": time.time()})
        return True

    def add_social(self, card_id: str, platform: str, handle: str) -> bool:
        c = self._cards.get(card_id)
        if c:
            c.socials[platform] = handle
            return True
        return False

    def add_crypto(self, card_id: str, chain: str, address: str) -> bool:
        c = self._cards.get(card_id)
        if c:
            c.crypto_addresses[chain] = address
            return True
        return False

    def delete(self, card_id: str) -> bool:
        c = self._cards.get(card_id)
        if c:
            self._user_cards.pop(c.owner, None)
            del self._cards[card_id]
            return True
        return False

    def stats(self) -> dict:
        total_views = sum(c.views for c in self._cards.values())
        return {'cards': self.card_count, 'shares': len(self._shared), 'views': total_views}
