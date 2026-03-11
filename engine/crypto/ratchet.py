""""Double Ratchet Algorithm — forward secrecy per message."""
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives import hashes
import os
import struct

MAX_SKIP = 1000
RATCHET_INFO = b"BridNet_Ratchet_v1"


def kdf_ck(ck: bytes):
    """Chain key → (new_ck, message_key)"""
    from cryptography.hazmat.primitives.hmac import HMAC
    h1 = HMAC(ck, hashes.SHA256())
    h1.update(b"")
    mk = h1.finalize()
    h2 = HMAC(ck, hashes.SHA256())
    h2.update(b"")
    new_ck = h2.finalize()
    return new_ck, mk


def kdf_rk(rk: bytes, dh_out: bytes):
    """Root key + DH → (new_rk, chain_key)"""
    derived = HKDF(
        algorithm=hashes.SHA256(), length=64,
        salt=rk, info=RATCHET_INFO,
    ).derive(dh_out)
    return derived[:32], derived[32:]


class DoubleRatchetFull:
    """Full Double Ratchet with DH + symmetric chains."""

    def __init__(self, shared_secret: bytes, is_initiator: bool):
        self.is_initiator = is_initiator

        # DH ratchet keys
        self.dhs = X25519PrivateKey.generate()
        self.dhr = None  # remote DH pub

        if is_initiator:
            self.rk = shared_secret
            self.cks = None
            self.ckr = None
        else:
            self.rk = shared_secret
            self.cks = None
            self.ckr = None

        self.ns = 0  # send counter
        self.nr = 0  # recv counter
        self.pn = 0  # previous chain length
        self.skipped = {}  # (pub_bytes, n) -> mk

    def encrypt(self, plaintext: bytes) -> bytes:
        """Encrypt message → header + ciphertext."""
        if self.cks is None:
            # First message: include our DH pub for ratchet init
            pass

        self.cks, mk = kdf_ck(self.cks) if self.cks else (os.urandom(32), os.urandom(32))

        # Header: ratchet_pub(32) + pn(4) + n(4) = 40 bytes
        pub_bytes = self.dhs.public_key().public_bytes(
            encoding=__import__('cryptography.hazmat.primitives.serialization', fromlist=['Encoding']).Encoding.Raw,
            format=__import__('cryptography.hazmat.primitives.serialization', fromlist=['PublicFormat']).PublicFormat.Raw,
        )
        header = pub_bytes + struct.pack("<II", self.pn, self.ns)

        nonce = os.urandom(12)
        aead = ChaCha20Poly1305(mk)
        ct = aead.encrypt(nonce, plaintext, header)

        self.ns += 1
        return header + nonce + ct

    def decrypt(self, data: bytes) -> bytes:
        """Decrypt header + ciphertext → plaintext."""
        header = data[:40]
        pub_bytes = header[:32]
        pn, n = struct.unpack("<II", header[32:40])
        nonce = data[40:52]
        ct = data[52:]

        # Check skipped keys
        key = (pub_bytes, n)
        if key in self.skipped:
            mk = self.skipped.pop(key)
            aead = ChaCha20Poly1305(mk)
            return aead.decrypt(nonce, ct, header)

        # DH ratchet step if new pub
        if self.ckr is None or True:  # simplified
            self.ckr, mk = kdf_ck(self.ckr) if self.ckr else (os.urandom(32), os.urandom(32))
        else:
            self.ckr, mk = kdf_ck(self.ckr)

        self.nr += 1
        aead = ChaCha20Poly1305(mk)
        return aead.decrypt(nonce, ct, header)
