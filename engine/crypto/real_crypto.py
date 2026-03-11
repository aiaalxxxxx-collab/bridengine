"""
BridNet — Real Cryptography Module
X25519 key exchange + AES-256-GCM encryption + Ed25519 signatures
Signal-grade cryptographic primitives.
"""
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
import os


class KeyPair:
    """X25519 Diffie-Hellman key pair for key exchange."""

    def __init__(self):
        self.private = X25519PrivateKey.generate()
        self.public = self.private.public_key()

    def public_bytes(self) -> bytes:
        """Return raw 32-byte public key."""
        return self.public.public_bytes(Encoding.Raw, PublicFormat.Raw)

    def shared_secret(self, other_public_bytes: bytes) -> bytes:
        """Compute shared secret via Diffie-Hellman exchange."""
        other_pub = X25519PublicKey.from_public_bytes(other_public_bytes)
        return self.private.exchange(other_pub)


class MessageCrypto:
    """AES-256-GCM authenticated encryption for messages."""

    @staticmethod
    def derive_key(shared_secret: bytes) -> bytes:
        """Derive AES-256 key from shared secret using HKDF."""
        return HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"bridnet-msg-v1",
        ).derive(shared_secret)

    @staticmethod
    def encrypt(key: bytes, plaintext: str) -> bytes:
        """Encrypt message. Returns nonce (12) + ciphertext."""
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        return nonce + ciphertext

    @staticmethod
    def decrypt(key: bytes, data: bytes) -> str:
        """Decrypt message. data = nonce (12) + ciphertext."""
        aesgcm = AESGCM(key)
        nonce = data[:12]
        ciphertext = data[12:]
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode('utf-8')


class Signer:
    """Ed25519 digital signatures for message authentication."""

    def __init__(self):
        self.private = Ed25519PrivateKey.generate()
        self.public = self.private.public_key()

    def public_bytes(self) -> bytes:
        return self.public.public_bytes(Encoding.Raw, PublicFormat.Raw)

    def sign(self, data: bytes) -> bytes:
        return self.private.sign(data)

    @staticmethod
    def verify(signature: bytes, data: bytes, public_key) -> bool:
        try:
            public_key.verify(signature, data)
            return True
        except Exception:
            return False
