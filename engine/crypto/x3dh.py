"""X3DH (Extended Triple Diffie-Hellman) — offline key agreement."""
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import os


class X3DHBundle:
    """Published prekey bundle for offline key exchange."""
    def __init__(self, ik_pub, spk_pub, spk_sig, opk_pub=None):
        self.ik_pub = ik_pub
        self.spk_pub = spk_pub
        self.spk_sig = spk_sig
        self.opk_pub = opk_pub


class X3DH:
    INFO = b"BridEngine_X3DH_v1"

    @staticmethod
    def generate_keypair():
        sk = X25519PrivateKey.generate()
        return sk, sk.public_key()

    def initiate(self, my_ik, peer_ik_pub, peer_spk_pub, peer_opk_pub=None):
        ek = X25519PrivateKey.generate()
        dh1 = my_ik.exchange(peer_spk_pub)
        dh2 = ek.exchange(peer_ik_pub)
        dh3 = ek.exchange(peer_spk_pub)

        dh_concat = dh1 + dh2 + dh3
        if peer_opk_pub:
            dh4 = ek.exchange(peer_opk_pub)
            dh_concat += dh4

        sk = HKDF(
            algorithm=SHA256(), length=32,
            salt=b"\x00" * 32, info=self.INFO,
        ).derive(dh_concat)

        return sk, ek.public_key()

    def respond(self, my_ik, my_spk, my_opk, peer_ik_pub, peer_ek_pub):
        dh1 = my_spk.exchange(peer_ik_pub)
        dh2 = my_ik.exchange(peer_ek_pub)
        dh3 = my_spk.exchange(peer_ek_pub)

        dh_concat = dh1 + dh2 + dh3
        if my_opk:
            dh4 = my_opk.exchange(peer_ek_pub)
            dh_concat += dh4

        sk = HKDF(
            algorithm=SHA256(), length=32,
            salt=b"\x00" * 32, info=self.INFO,
        ).derive(dh_concat)

        return sk

    @staticmethod
    def generate_opks(count=100):
        return [X25519PrivateKey.generate() for _ in range(count)]
