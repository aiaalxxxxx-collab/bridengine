"""
BridEngine Feature #88 — Marketplace (was #89 in MD)
Buy/sell goods inside messenger. P2P commerce.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class ListingState(Enum):
    ACTIVE = "active"
    SOLD = "sold"
    RESERVED = "reserved"
    REMOVED = "removed"

@dataclass
class Listing:
    listing_id: str
    seller: str
    title: str
    description: str
    price: float
    currency: str = "BRID"
    state: ListingState = ListingState.ACTIVE
    category: str = ""
    images: List[str] = field(default_factory=list)
    created: float = field(default_factory=time.time)
    buyer: str = ""

class Marketplace:
    def __init__(self):
        self._listings: Dict[str, Listing] = {}
        self._orders: List[Dict] = []
        self._counter = 0

    @property
    def listing_count(self) -> int:
        return len(self._listings)

    @property
    def active_count(self) -> int:
        return sum(1 for l in self._listings.values() if l.state == ListingState.ACTIVE)

    def list_item(self, seller: str, title: str, description: str, price: float,
                  category: str = "", currency: str = "BRID") -> Listing:
        self._counter += 1
        lid = hashlib.sha256(f"listing:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        listing = Listing(listing_id=lid, seller=seller, title=title,
                          description=description, price=price, category=category, currency=currency)
        self._listings[lid] = listing
        return listing

    def buy(self, listing_id: str, buyer: str) -> bool:
        l = self._listings.get(listing_id)
        if not l or l.state != ListingState.ACTIVE or l.seller == buyer:
            return False
        l.state = ListingState.SOLD
        l.buyer = buyer
        self._orders.append({"listing": listing_id, "buyer": buyer, "ts": time.time()})
        return True

    def reserve(self, listing_id: str, buyer: str) -> bool:
        l = self._listings.get(listing_id)
        if not l or l.state != ListingState.ACTIVE:
            return False
        l.state = ListingState.RESERVED
        l.buyer = buyer
        return True

    def remove(self, listing_id: str) -> bool:
        l = self._listings.get(listing_id)
        if l and l.state == ListingState.ACTIVE:
            l.state = ListingState.REMOVED
            return True
        return False

    def search(self, query: str = "", category: str = "") -> List[Listing]:
        results = [l for l in self._listings.values() if l.state == ListingState.ACTIVE]
        if query:
            q = query.lower()
            results = [l for l in results if q in l.title.lower() or q in l.description.lower()]
        if category:
            results = [l for l in results if l.category == category]
        return results

    def get_listing(self, listing_id: str) -> Optional[Listing]:
        return self._listings.get(listing_id)

    def get_seller_listings(self, seller: str) -> List[Listing]:
        return [l for l in self._listings.values() if l.seller == seller]

    def get_orders(self, buyer: str = None) -> List[Dict]:
        if buyer:
            return [o for o in self._orders if o['buyer'] == buyer]
        return list(self._orders)

    def stats(self) -> dict:
        return {
            'listings': self.listing_count,
            'active': self.active_count,
            'sold': sum(1 for l in self._listings.values() if l.state == ListingState.SOLD),
        }
