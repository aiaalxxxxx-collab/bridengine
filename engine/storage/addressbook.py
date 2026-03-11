"""
BridEngine Feature #68 — Crypto Address Book
Send crypto by name, not address. Contact-linked wallets.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class CryptoContact:
    contact_id: str
    name: str
    addresses: Dict[str, str] = field(default_factory=dict)
    verified: bool = False
    created: float = field(default_factory=time.time)
    notes: str = ""
    tags: List[str] = field(default_factory=list)

class CryptoAddressBook:
    def __init__(self):
        self._contacts: Dict[str, CryptoContact] = {}
        self._name_index: Dict[str, str] = {}
        self._history: List[Dict] = []

    @property
    def contact_count(self) -> int:
        return len(self._contacts)

    def add(self, name: str, addresses: Dict[str, str] = None, notes: str = "",
            tags: List[str] = None) -> CryptoContact:
        cid = hashlib.sha256(f"contact:{name}:{time.time()}".encode()).hexdigest()[:12]
        c = CryptoContact(contact_id=cid, name=name, addresses=addresses or {},
                          notes=notes, tags=tags or [])
        self._contacts[cid] = c
        self._name_index[name.lower()] = cid
        return c

    def remove(self, contact_id: str) -> bool:
        c = self._contacts.get(contact_id)
        if c:
            self._name_index.pop(c.name.lower(), None)
            del self._contacts[contact_id]
            return True
        return False

    def find_by_name(self, name: str) -> Optional[CryptoContact]:
        cid = self._name_index.get(name.lower())
        return self._contacts.get(cid) if cid else None

    def get_address(self, name: str, chain: str) -> Optional[str]:
        c = self.find_by_name(name)
        return c.addresses.get(chain) if c else None

    def set_address(self, contact_id: str, chain: str, address: str) -> bool:
        c = self._contacts.get(contact_id)
        if c:
            c.addresses[chain] = address
            return True
        return False

    def verify(self, contact_id: str) -> bool:
        c = self._contacts.get(contact_id)
        if c:
            c.verified = True
            return True
        return False

    def search(self, query: str) -> List[CryptoContact]:
        q = query.lower()
        return [c for c in self._contacts.values()
                if q in c.name.lower() or q in c.notes.lower()
                or any(q in t for t in c.tags)]

    def search_by_tag(self, tag: str) -> List[CryptoContact]:
        return [c for c in self._contacts.values() if tag in c.tags]

    def list_all(self) -> List[CryptoContact]:
        return sorted(self._contacts.values(), key=lambda c: c.name.lower())

    def export(self) -> List[Dict]:
        return [{"name": c.name, "addresses": c.addresses, "tags": c.tags}
                for c in self._contacts.values()]

    def import_contacts(self, data: List[Dict]) -> int:
        count = 0
        for item in data:
            if "name" in item:
                self.add(item["name"], item.get("addresses", {}), tags=item.get("tags", []))
                count += 1
        return count

    def stats(self) -> dict:
        total_addrs = sum(len(c.addresses) for c in self._contacts.values())
        verified = sum(1 for c in self._contacts.values() if c.verified)
        return {'contacts': self.contact_count, 'addresses': total_addrs, 'verified': verified}
