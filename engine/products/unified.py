"""DUNGEON 9: PRODUCT ASSEMBLY - Boss 39: UNIFIED PRODUCT."""

import time
import hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum


class LaunchMode(Enum):
    MESSENGER = "messenger"
    BROWSER = "browser"
    BOTH = "both"


@dataclass
class CryptoIdentity:
    """Shared cryptographic identity across products."""
    user_id: int
    public_key: bytes
    display_name: str = ""
    created: float = field(default_factory=time.time)

    @property
    def fingerprint(self) -> str:
        h = hashlib.sha256(self.public_key).hexdigest()
        return ":".join(h[i:i+4] for i in range(0, 32, 4))

    @property
    def short_id(self) -> str:
        return self.fingerprint[:19]


@dataclass
class SharedContact:
    """Contact shared between messenger and browser."""
    user_id: int
    display_name: str
    public_key: Optional[bytes] = None
    phone: str = ""
    email: str = ""
    is_verified: bool = False
    last_seen: float = 0.0

    @property
    def has_crypto(self) -> bool:
        return self.public_key is not None


class AddressBook:
    """Shared address book for BridNet + BridBrowser."""

    def __init__(self):
        self._contacts: Dict[int, SharedContact] = {}

    def add_contact(self, contact: SharedContact):
        self._contacts[contact.user_id] = contact

    def remove_contact(self, user_id: int):
        self._contacts.pop(user_id, None)

    def get_contact(self, user_id: int) -> Optional[SharedContact]:
        return self._contacts.get(user_id)

    def search(self, query: str) -> List[SharedContact]:
        q = query.lower()
        return [c for c in self._contacts.values()
                if q in c.display_name.lower() or q in c.email.lower()]

    @property
    def count(self) -> int:
        return len(self._contacts)

    @property
    def verified_count(self) -> int:
        return sum(1 for c in self._contacts.values() if c.is_verified)


@dataclass
class ShareLink:
    """Share link between BridNet and BridBrowser."""
    url: str
    title: str = ""
    description: str = ""
    source: str = ""  # "messenger" or "browser"
    timestamp: float = field(default_factory=time.time)


class FileSharing:
    """Cross-product file sharing."""

    def __init__(self, max_size_mb: int = 2048):
        self.max_size_mb = max_size_mb
        self._shared_files: List[dict] = []

    def share_file(self, path: str, from_product: str,
                   to_product: str, size_bytes: int = 0) -> dict:
        entry = {
            "path": path,
            "from": from_product,
            "to": to_product,
            "size": size_bytes,
            "timestamp": time.time(),
        }
        self._shared_files.append(entry)
        return entry

    @property
    def shared_count(self) -> int:
        return len(self._shared_files)


class VPNProxy:
    """Built-in VPN/Tor proxy for privacy."""

    def __init__(self):
        self._mode = "direct"  # direct, tor, vpn
        self._connected = False
        self._exit_node: str = ""

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect_tor(self) -> bool:
        self._mode = "tor"
        self._connected = True
        self._exit_node = "tor_exit_1"
        return True

    def connect_vpn(self, server: str = "auto") -> bool:
        self._mode = "vpn"
        self._connected = True
        self._exit_node = server
        return True

    def disconnect(self):
        self._mode = "direct"
        self._connected = False
        self._exit_node = ""

    @property
    def exit_node(self) -> str:
        return self._exit_node


class UnifiedLauncher:
    """Unified BridNet+BridBrowser launcher."""

    VERSION = "1.0.0"

    def __init__(self, mode: LaunchMode = LaunchMode.BOTH):
        self.mode = mode
        self.identity: Optional[CryptoIdentity] = None
        self.address_book = AddressBook()
        self.file_sharing = FileSharing()
        self.vpn = VPNProxy()
        self._shared_links: List[ShareLink] = []
        self._started = False

    @property
    def is_started(self) -> bool:
        return self._started

    def set_identity(self, identity: CryptoIdentity):
        self.identity = identity

    def start(self):
        self._started = True

    def stop(self):
        self._started = False

    def share_link(self, url: str, title: str = "",
                   source: str = "browser") -> ShareLink:
        link = ShareLink(url=url, title=title, source=source)
        self._shared_links.append(link)
        return link

    @property
    def shared_link_count(self) -> int:
        return len(self._shared_links)

    @property
    def messenger_enabled(self) -> bool:
        return self.mode in (LaunchMode.MESSENGER, LaunchMode.BOTH)

    @property
    def browser_enabled(self) -> bool:
        return self.mode in (LaunchMode.BROWSER, LaunchMode.BOTH)
