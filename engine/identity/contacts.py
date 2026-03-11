"""Boss 55: CONTACT DISCOVERY."""
import hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional

@dataclass
class DiscoveredContact:
    user_id: int
    username: str
    display_name: str = ""
    method: str = ""  # "phone_hash", "username", "qr", "nearby"

class ContactDiscovery:
    def __init__(self):
        self._phone_hashes: Dict[str, int] = {}
        self._username_index: Dict[str, int] = {}
        self._nearby_cache: Dict[int, List[int]] = {}

    def register_phone(self, user_id: int, phone: str):
        h = hashlib.sha256(phone.encode()).hexdigest()
        self._phone_hashes[h] = user_id

    def register_username(self, user_id: int, username: str):
        self._username_index[username.lower()] = user_id

    def find_by_phone_hash(self, phone: str) -> Optional[int]:
        h = hashlib.sha256(phone.encode()).hexdigest()
        return self._phone_hashes.get(h)

    def find_by_username(self, username: str) -> Optional[int]:
        return self._username_index.get(username.lower())

    def scan_qr(self, qr_data: str) -> Optional[DiscoveredContact]:
        if qr_data.startswith("brid:"):
            parts = qr_data.split(":")
            if len(parts) >= 3:
                return DiscoveredContact(
                    user_id=int(parts[1]), username=parts[2], method="qr")
        return None

    def report_nearby(self, user_id: int, nearby_ids: List[int]):
        self._nearby_cache[user_id] = nearby_ids

    def get_nearby(self, user_id: int) -> List[int]:
        return self._nearby_cache.get(user_id, [])

    @property
    def registered_phones(self) -> int:
        return len(self._phone_hashes)

    @property
    def registered_usernames(self) -> int:
        return len(self._username_index)
