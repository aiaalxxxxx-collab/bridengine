"""Boss 54: IDENTITY SYSTEM."""
import time, secrets, hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class Keypair:
    public_key: bytes
    private_key: bytes

@dataclass
class Account:
    user_id: int
    username: str
    display_name: str = ""
    bio: str = ""
    avatar_url: str = ""
    phone: str = ""
    email: str = ""
    keypair: Optional[Keypair] = None
    created: float = field(default_factory=time.time)
    linked_devices: int = 1
    max_devices: int = 5
    seed_phrase: str = ""

    @property
    def has_crypto(self) -> bool:
        return self.keypair is not None

    @property
    def can_link_device(self) -> bool:
        return self.linked_devices < self.max_devices

    @property
    def is_anonymous(self) -> bool:
        return not self.phone and not self.email

class IdentitySystem:
    def __init__(self):
        self._accounts: Dict[int, Account] = {}
        self._usernames: Dict[str, int] = {}

    def create_account(self, username: str, display_name: str = "") -> Account:
        if username in self._usernames:
            raise ValueError(f"Username {username} taken")
        uid = len(self._accounts) + 1
        kp = Keypair(public_key=secrets.token_bytes(32), private_key=secrets.token_bytes(64))
        words = [secrets.token_hex(2) for _ in range(12)]
        seed = " ".join(words)
        acc = Account(user_id=uid, username=username, display_name=display_name or username,
                      keypair=kp, seed_phrase=seed)
        self._accounts[uid] = acc
        self._usernames[username] = uid
        return acc

    def get_by_username(self, username: str) -> Optional[Account]:
        uid = self._usernames.get(username)
        return self._accounts.get(uid) if uid else None

    def get_by_id(self, user_id: int) -> Optional[Account]:
        return self._accounts.get(user_id)

    def link_device(self, user_id: int) -> bool:
        acc = self._accounts.get(user_id)
        if acc and acc.can_link_device:
            acc.linked_devices += 1
            return True
        return False

    def recover(self, seed_phrase: str) -> Optional[Account]:
        for acc in self._accounts.values():
            if acc.seed_phrase == seed_phrase:
                return acc
        return None

    @property
    def account_count(self) -> int:
        return len(self._accounts)
