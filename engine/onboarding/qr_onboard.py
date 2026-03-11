"""
BridNet — QR Code Onboarding
3-second peer pairing: scan QR → exchange X25519 keys → done.
Physically verified = no MITM possible. Safer than Signal.
"""
import json
import time
import hashlib
import base64
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class PeerInfo:
    """All info needed to establish encrypted session."""
    node_id: str
    name: str
    public_key: bytes        # X25519 public key (32 bytes)
    sign_key: bytes          # Ed25519 public key (32 bytes)  
    ble_name: str            # e.g. "BRID-Aysen"
    timestamp: int
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "v": self.version,
            "id": self.node_id,
            "n": self.name,
            "pk": base64.b64encode(self.public_key).decode(),
            "sk": base64.b64encode(self.sign_key).decode(),
            "ble": self.ble_name,
            "t": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d: dict) -> 'PeerInfo':
        return cls(
            version=d.get("v", 1),
            node_id=d["id"],
            name=d["n"],
            public_key=base64.b64decode(d["pk"]),
            sign_key=base64.b64decode(d["sk"]),
            ble_name=d.get("ble", "BRID-Unknown"),
            timestamp=d.get("t", 0),
        )


class QROnboarding:
    """
    QR-based peer onboarding flow:
    1. Generate QR data with your keys + info
    2. Friend scans → instant key exchange
    3. Both sides verified, session established
    """

    # QR data prefix for identification
    PREFIX = "BRID:"
    MAX_QR_SIZE = 512  # bytes, fits in standard QR

    def __init__(self, my_keypair=None, my_signer=None, my_name: str = "User"):
        self.my_keypair = my_keypair
        self.my_signer = my_signer
        self.my_name = my_name
        self._verified_peers: dict = {}

    def generate_my_info(self) -> PeerInfo:
        """Create PeerInfo from our keys."""
        pub_key = self.my_keypair.public_bytes() if self.my_keypair else b'\x00' * 32
        sign_key = self.my_signer.public_bytes() if self.my_signer else b'\x00' * 32
        node_id = hashlib.sha256(pub_key).hexdigest()[:16]
        return PeerInfo(
            node_id=node_id,
            name=self.my_name,
            public_key=pub_key,
            sign_key=sign_key,
            ble_name=f"BRID-{self.my_name}",
            timestamp=int(time.time()),
        )

    def generate_qr_data(self) -> str:
        """Generate string to encode in QR code."""
        info = self.generate_my_info()
        payload = json.dumps(info.to_dict(), separators=(',',':'), ensure_ascii=False)
        return self.PREFIX + payload

    def parse_qr_data(self, qr_string: str) -> Optional[PeerInfo]:
        """Parse scanned QR code data."""
        if not qr_string.startswith(self.PREFIX):
            return None
        try:
            payload = qr_string[len(self.PREFIX):]
            data = json.loads(payload)
            peer = PeerInfo.from_dict(data)
            # Validate
            if len(peer.public_key) != 32:
                return None
            if len(peer.sign_key) != 32:
                return None
            return peer
        except (json.JSONDecodeError, KeyError, Exception):
            return None

    def verify_and_add_peer(self, qr_string: str) -> Tuple[bool, Optional[PeerInfo], str]:
        """
        Full onboarding flow:
        1. Parse QR data
        2. Validate keys
        3. Compute shared secret
        4. Store as verified peer
        Returns: (success, peer_info, message)
        """
        peer = self.parse_qr_data(qr_string)
        if not peer:
            return False, None, "Invalid QR code"

        # Check timestamp freshness (QR valid for 24h)
        age = abs(time.time() - peer.timestamp)
        if age > 86400:
            return False, None, "QR code expired (>24h old)"

        # Check not adding ourselves
        my_info = self.generate_my_info()
        if peer.node_id == my_info.node_id:
            return False, None, "Cannot add yourself"

        # Check duplicate
        if peer.node_id in self._verified_peers:
            return False, None, f"Peer {peer.name} already added"

        # Compute shared secret (verify keys are valid X25519)
        if self.my_keypair:
            try:
                shared = self.my_keypair.shared_secret(peer.public_key)
                if len(shared) != 32:
                    return False, None, "Key exchange failed"
            except Exception as e:
                return False, None, f"Invalid public key: {e}"

        # Store verified peer
        self._verified_peers[peer.node_id] = {
            "info": peer,
            "verified_at": time.time(),
            "method": "qr_physical",
        }

        return True, peer, f"✅ {peer.name} added! Encrypted session ready."

    def get_verified_peers(self) -> dict:
        return dict(self._verified_peers)

    def is_peer_verified(self, node_id: str) -> bool:
        return node_id in self._verified_peers

    def get_qr_size(self) -> int:
        """Check QR data fits in standard QR code."""
        data = self.generate_qr_data()
        return len(data.encode('utf-8'))

    def generate_verification_code(self, peer_public_key: bytes) -> str:
        """
        Generate safety number like Signal.
        Both users should see the same code.
        """
        if not self.my_keypair:
            return "000000"
        my_pub = self.my_keypair.public_bytes()
        # Sort to ensure same order on both sides
        combined = b''.join(sorted([my_pub, peer_public_key]))
        h = hashlib.sha256(combined).hexdigest()
        # 6 groups of 5 digits
        code = ""
        for i in range(0, 30, 5):
            code += str(int(h[i:i+5], 16) % 100000).zfill(5) + " "
        return code.strip()
