"""Boss 46: BRIDBUSINESS."""
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class BusinessProfile:
    business_id: int
    name: str
    category: str = ""
    description: str = ""
    address: str = ""
    hours: str = ""
    website: str = ""
    is_verified: bool = False

@dataclass
class AutoReply:
    trigger: str  # "welcome", "away", "keyword:hello"
    message: str
    is_active: bool = True

@dataclass
class QuickReply:
    shortcut: str
    message: str

@dataclass
class CRMLabel:
    name: str
    color: str = "#007AFF"
    contact_count: int = 0

@dataclass
class ProductItem:
    product_id: int
    name: str
    price: float
    description: str = ""
    image_url: str = ""
    in_stock: bool = True

class BusinessPlatform:
    def __init__(self):
        self._profiles: Dict[int, BusinessProfile] = {}
        self._auto_replies: Dict[int, List[AutoReply]] = {}
        self._quick_replies: Dict[int, List[QuickReply]] = {}
        self._labels: Dict[int, List[CRMLabel]] = {}
        self._catalog: Dict[int, List[ProductItem]] = {}

    def register(self, business_id: int, name: str, category: str = "") -> BusinessProfile:
        bp = BusinessProfile(business_id=business_id, name=name, category=category)
        self._profiles[business_id] = bp
        return bp

    def get_profile(self, business_id: int) -> Optional[BusinessProfile]:
        return self._profiles.get(business_id)

    def add_auto_reply(self, business_id: int, trigger: str, message: str) -> AutoReply:
        ar = AutoReply(trigger=trigger, message=message)
        self._auto_replies.setdefault(business_id, []).append(ar)
        return ar

    def get_auto_reply(self, business_id: int, trigger: str) -> Optional[AutoReply]:
        for ar in self._auto_replies.get(business_id, []):
            if ar.trigger == trigger and ar.is_active:
                return ar
        return None

    def add_quick_reply(self, business_id: int, shortcut: str, message: str):
        qr = QuickReply(shortcut=shortcut, message=message)
        self._quick_replies.setdefault(business_id, []).append(qr)
        return qr

    def add_label(self, business_id: int, name: str, color: str = "#007AFF") -> CRMLabel:
        label = CRMLabel(name=name, color=color)
        self._labels.setdefault(business_id, []).append(label)
        return label

    def add_product(self, business_id: int, name: str, price: float, desc: str = "") -> ProductItem:
        pid = sum(len(v) for v in self._catalog.values()) + 1
        item = ProductItem(product_id=pid, name=name, price=price, description=desc)
        self._catalog.setdefault(business_id, []).append(item)
        return item

    def get_catalog(self, business_id: int) -> List[ProductItem]:
        return self._catalog.get(business_id, [])

    @property
    def business_count(self) -> int:
        return len(self._profiles)
