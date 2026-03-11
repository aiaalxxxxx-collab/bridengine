"""BOSS 19: Sealed Sender — Anonymous delivery. Relay can't see sender."""
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes, serialization
from hashlib import sha256
from struct import pack, unpack
from os import urandom
from time import time
from typing import Tuple, Set
import logging
log = logging.getLogger("crypto.sealed")
_RAW=serialization.Encoding.Raw; _PUB=serialization.PublicFormat.Raw
SEAL_INFO=b"bn-seal"; SEAL_WINDOW=120

class SenderCertificate:
    VERSION = 1
    def __init__(self, sid, ik_sign_pub, ik_pub, expires, sig=b""):
        self.sender_id=sid[:8].ljust(8,b"\x00"); self.ik_sign_pub=ik_sign_pub
        self.ik_pub=ik_pub; self.expires=expires; self.signature=sig
    def body(self):
        return pack(">B8s32s32sI",self.VERSION,self.sender_id,self.ik_sign_pub,self.ik_pub,self.expires)
    def encode(self): return self.body()+self.signature
    @classmethod
    def decode(cls, data):
        v,sid,iks,ik,exp = unpack(">B8s32s32sI",data[:77]); return cls(sid,iks,ik,exp,data[77:141])
    @property
    def is_expired(self): return int(time())>self.expires
    def verify(self, ca_pub):
        try: Ed25519PublicKey.from_public_bytes(ca_pub).verify(self.signature,self.body()); return True
        except: return False

class CertificateAuthority:
    def __init__(self, sk=None):
        self._sk = sk or Ed25519PrivateKey.generate()
        self.public_key = self._sk.public_key().public_bytes(_RAW,_PUB)
    def issue(self, sid, ik_sign_pub, ik_pub, ttl=86400):
        c = SenderCertificate(sid,ik_sign_pub,ik_pub,int(time())+ttl)
        c.signature = self._sk.sign(c.body()); return c

class SealedSender:
    def __init__(self):
        self._seen: Set[bytes]=set(); self._seen_ts={}
    def seal(self, sender_ik, cert, recip_pub, inner):
        ek=X25519PrivateKey.generate(); ek_pub=ek.public_key().public_bytes(_RAW,_PUB)
        shared=ek.exchange(X25519PublicKey.from_public_bytes(recip_pub))
        key=HKDF(hashes.SHA256(),32,b"\x00"*32,SEAL_INFO).derive(shared)
        nonce=urandom(12); aad=ek_pub+recip_pub
        pt=pack(">I",int(time()))+cert.encode()+inner
        return ek_pub+nonce+ChaCha20Poly1305(key).encrypt(nonce,pt,aad)
    def unseal(self, recip_ik, recip_pub, envelope, ca_pub=None):
        ek_pub,nonce,ct = envelope[:32],envelope[32:44],envelope[44:]
        shared=recip_ik.exchange(X25519PublicKey.from_public_bytes(ek_pub))
        key=HKDF(hashes.SHA256(),32,b"\x00"*32,SEAL_INFO).derive(shared)
        pt=ChaCha20Poly1305(key).decrypt(nonce,ct,ek_pub+recip_pub)
        ts=unpack(">I",pt[:4])[0]; now=int(time())
        if abs(now-ts)>SEAL_WINDOW: raise ValueError("Sealed envelope expired")
        h=sha256(envelope).digest()[:16]
        if h in self._seen: raise ValueError("Replay detected")
        self._seen.add(h); self._seen_ts[h]=now
        for k in [k for k,t in self._seen_ts.items() if now-t>SEAL_WINDOW]:
            self._seen.discard(k); del self._seen_ts[k]
        cert=SenderCertificate.decode(pt[4:145]); inner=pt[145:]
        if cert.is_expired: raise ValueError("Cert expired")
        if ca_pub and not cert.verify(ca_pub): raise ValueError("Bad cert sig")
        return cert, inner
    @staticmethod
    def seal_simple(recip_pub, sid, inner):
        ek=X25519PrivateKey.generate(); ek_pub=ek.public_key().public_bytes(_RAW,_PUB)
        shared=ek.exchange(X25519PublicKey.from_public_bytes(recip_pub))
        key=HKDF(hashes.SHA256(),32,b"\x00"*32,SEAL_INFO).derive(shared)
        nonce=urandom(12); s=sid[:8].ljust(8,b"\x00")
        ct=ChaCha20Poly1305(key).encrypt(nonce,pack(">I",int(time()))+s+inner,ek_pub+recip_pub)
        return ek_pub+nonce+ct
    @staticmethod
    def unseal_simple(recip_ik, recip_pub, envelope):
        ek_pub,nonce,ct = envelope[:32],envelope[32:44],envelope[44:]
        shared=recip_ik.exchange(X25519PublicKey.from_public_bytes(ek_pub))
        key=HKDF(hashes.SHA256(),32,b"\x00"*32,SEAL_INFO).derive(shared)
        pt=ChaCha20Poly1305(key).decrypt(nonce,ct,ek_pub+recip_pub)
        if abs(int(time())-unpack(">I",pt[:4])[0])>SEAL_WINDOW: raise ValueError("Expired")
        return pt[4:12], pt[12:]


# === BOSS 12: Enhanced Sealed Sender ===
class SealedEnvelope:
    """Hide sender identity from relay."""

    @staticmethod
    def seal(sender_id: bytes, payload: bytes, recipient_pub) -> bytes:
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        import os

        ek = X25519PrivateKey.generate()
        shared = ek.exchange(recipient_pub)
        nonce = os.urandom(12)
        aead = ChaCha20Poly1305(shared)
        inner = sender_id + payload
        ct = aead.encrypt(nonce, inner, None)

        ek_pub = ek.public_key().public_bytes(
            encoding=__import__('cryptography.hazmat.primitives.serialization', fromlist=['Encoding']).Encoding.Raw,
            format=__import__('cryptography.hazmat.primitives.serialization', fromlist=['PublicFormat']).PublicFormat.Raw,
        )
        return ek_pub + nonce + ct

    @staticmethod
    def unseal(data: bytes, recipient_private) -> tuple:
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

        ek_pub = X25519PublicKey.from_public_bytes(data[:32])
        nonce = data[32:44]
        ct = data[44:]

        shared = recipient_private.exchange(ek_pub)
        aead = ChaCha20Poly1305(shared)
        inner = aead.decrypt(nonce, ct, None)

        sender_id = inner[:8]
        payload = inner[8:]
        return sender_id, payload
