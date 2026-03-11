"""BOSS 17: X3DH + Double Ratchet — Full Signal Protocol."""
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes, serialization
from hmac import new as _hmac, compare_digest
from hashlib import sha256
from struct import pack, unpack
from os import urandom
from time import time
from typing import Tuple, Dict, Any
import ctypes, logging
log = logging.getLogger("crypto.signal")
_RAW = serialization.Encoding.Raw
_PUB = serialization.PublicFormat.Raw
_PRV = serialization.PrivateFormat.Raw
_NOE = serialization.NoEncryption()
MAX_SKIP = 256
_PAD_BLOCK = 64
X3DH_INFO = b"blocknet-x3dh"
RATCHET_INFO = b"dr-rk"

def _newkey():
    k = X25519PrivateKey.generate()
    return k, k.public_key().public_bytes(_RAW, _PUB)
def _dh(priv, pub_bytes):
    return priv.exchange(X25519PublicKey.from_public_bytes(pub_bytes))
def _kdf_rk(rk, dh_out):
    out = HKDF(hashes.SHA256(), 64, rk, RATCHET_INFO).derive(dh_out)
    return out[:32], out[32:]
def _kdf_ck(ck):
    mk = bytearray(_hmac(ck, b"\x01", sha256).digest())
    ck2 = _hmac(ck, b"\x02", sha256).digest()
    return ck2, mk
def _wipe(b):
    if isinstance(b, bytearray):
        ctypes.memset((ctypes.c_char * len(b)).from_buffer(b), 0, len(b))
def _pad(data):
    n = _PAD_BLOCK - (len(data) % _PAD_BLOCK)
    return data + bytes([n]) * n
def _unpad(data):
    n = data[-1]
    if n < 1 or n > _PAD_BLOCK or data[-n:] != bytes([n]) * n:
        raise ValueError("bad padding")
    return data[:-n]
def _priv_bytes(key):
    return key.private_bytes(_RAW, _PRV, _NOE)
def _pub_bytes(key):
    return key.public_key().public_bytes(_RAW, _PUB)

class RatchetState:
    """Double Ratchet state. AD = sorted(ik_a, ik_b) + header (lexicographic)."""
    __slots__ = ("dhs","dhs_pub","dhr","rk","cks","ckr","ns","nr","pn","skipped")
    def __init__(self):
        self.dhs = self.dhs_pub = self.dhr = None
        self.rk = self.cks = self.ckr = None
        self.ns = self.nr = self.pn = 0
        self.skipped = {}

    def snapshot(self):
        """Serialize state to plain bytes dict (no C objects) for backup."""
        return {
            "dhs_b": _priv_bytes(self.dhs) if self.dhs else None,
            "dhs_pub": self.dhs_pub, "dhr": self.dhr,
            "rk": self.rk, "cks": self.cks, "ckr": self.ckr,
            "ns": self.ns, "nr": self.nr, "pn": self.pn,
            "skipped": {k: bytes(v) for k, v in self.skipped.items()},
        }

    def restore(self, snap):
        """Restore state from snapshot."""
        self.dhs = X25519PrivateKey.from_private_bytes(snap["dhs_b"]) if snap["dhs_b"] else None
        self.dhs_pub = snap["dhs_pub"]; self.dhr = snap["dhr"]
        self.rk = snap["rk"]; self.cks = snap["cks"]; self.ckr = snap["ckr"]
        self.ns = snap["ns"]; self.nr = snap["nr"]; self.pn = snap["pn"]
        self.skipped = {k: bytearray(v) for k, v in snap["skipped"].items()}

    def to_dict(self):
        return {
            "dhs": _priv_bytes(self.dhs) if self.dhs else None,
            "dhs_pub": self.dhs_pub, "dhr": self.dhr,
            "rk": self.rk, "cks": self.cks, "ckr": self.ckr,
            "ns": self.ns, "nr": self.nr, "pn": self.pn,
            "skipped": {(k[0].hex(), k[1]): bytes(v) for k, v in self.skipped.items()},
        }

    @classmethod
    def from_dict(cls, d):
        st = cls()
        if d.get("dhs"): st.dhs = X25519PrivateKey.from_private_bytes(d["dhs"])
        st.dhs_pub = d.get("dhs_pub"); st.dhr = d.get("dhr")
        st.rk = d.get("rk"); st.cks = d.get("cks"); st.ckr = d.get("ckr")
        st.ns = d.get("ns",0); st.nr = d.get("nr",0); st.pn = d.get("pn",0)
        st.skipped = {(bytes.fromhex(k[0]), k[1]): bytearray(v) for k, v in d.get("skipped",{}).items()}
        return st

class DoubleRatchet:
    """Signal Double Ratchet. Wire: [dh:32][pn:4][ns:4][nonce:12][ct:N]"""
    __slots__ = ("st","ik_local","ik_remote","_on_state_change")
    def __init__(self, state, ik_local, ik_remote, on_state_change=None):
        self.st = state; self.ik_local = ik_local
        self.ik_remote = ik_remote; self._on_state_change = on_state_change
    @classmethod
    def init_alice(cls, sk, bob_pub, ik_local, ik_remote, cb=None):
        st = RatchetState(); st.dhs, st.dhs_pub = _newkey()
        st.dhr = bob_pub; st.rk, st.cks = _kdf_rk(sk, _dh(st.dhs, bob_pub))
        return cls(st, ik_local, ik_remote, cb)
    @classmethod
    def init_bob(cls, sk, bob_kp, ik_local, ik_remote, cb=None):
        st = RatchetState(); priv, pub = bob_kp
        st.dhs = X25519PrivateKey.from_private_bytes(priv) if isinstance(priv, bytes) else priv
        st.dhs_pub = pub; st.rk = sk
        return cls(st, ik_local, ik_remote, cb)
    def _ad(self, hdr):
        """AD = sorted(ik_local, ik_remote) lexicographically + header"""
        a, b = min(self.ik_local, self.ik_remote), max(self.ik_local, self.ik_remote)
        return a + b + hdr
    def encrypt(self, pt):
        st = self.st; st.cks, mk = _kdf_ck(st.cks)
        hdr = st.dhs_pub + pack(">II", st.pn, st.ns); st.ns += 1
        nonce = pack(">I", st.ns - 1).rjust(12, b"\x00")
        ct = ChaCha20Poly1305(bytes(mk)).encrypt(nonce, _pad(pt), self._ad(hdr))
        _wipe(mk); self._persist(); return hdr + nonce + ct
    def decrypt(self, msg):
        # Backup via serializable snapshot (не deepcopy — X25519 не picklable)
        snap = self.st.snapshot()
        try:
            hdr, nonce, ct = msg[:40], msg[40:52], msg[52:]
            dh_pub, pn, ns = hdr[:32], *unpack(">II", hdr[32:40])
            ad = self._ad(hdr)
            if (dh_pub, ns) in self.st.skipped:
                mk = self.st.skipped.pop((dh_pub, ns))
                pt = _unpad(ChaCha20Poly1305(bytes(mk)).decrypt(nonce, ct, ad))
                _wipe(mk); self._persist(); return pt
            if dh_pub != self.st.dhr:
                self._skip(pn); self._dh_step(dh_pub)
            self._skip(ns); self.st.ckr, mk = _kdf_ck(self.st.ckr); self.st.nr += 1
            pt = _unpad(ChaCha20Poly1305(bytes(mk)).decrypt(nonce, ct, ad))
            _wipe(mk); self._persist(); return pt
        except Exception:
            self.st.restore(snap); raise
    def _dh_step(self, pub):
        st = self.st; st.pn, st.ns, st.nr = st.ns, 0, 0; st.dhr = pub
        st.rk, st.ckr = _kdf_rk(st.rk, _dh(st.dhs, pub))
        st.dhs, st.dhs_pub = _newkey()
        st.rk, st.cks = _kdf_rk(st.rk, _dh(st.dhs, pub))
    def _skip(self, until):
        if self.st.ckr is None: return
        if until - self.st.nr > MAX_SKIP: raise OverflowError("skip limit")
        while self.st.nr < until:
            self.st.ckr, mk = _kdf_ck(self.st.ckr)
            self.st.skipped[(self.st.dhr, self.st.nr)] = mk; self.st.nr += 1
    def _persist(self):
        if len(self.st.skipped) > MAX_SKIP:
            for k in list(self.st.skipped)[:len(self.st.skipped)-MAX_SKIP]:
                _wipe(self.st.skipped.pop(k))
        if self._on_state_change: self._on_state_change(self)
    @property
    def state_dict(self): return self.st.to_dict()

class X3DH:
    """Extended Triple Diffie-Hellman. Ed25519 (signing) + X25519 (DH), cross-signed."""
    __slots__ = ("ik_sign","ik_sign_pub","ik","ik_pub","ik_sig",
                 "spk","spk_pub","spk_sig","spk_id","spk_ts",
                 "prev_spk","prev_spk_pub","opks","_opk_id")
    def __init__(self, sign_priv=None, dh_priv=None):
        if sign_priv and len(sign_priv)==32:
            self.ik_sign = Ed25519PrivateKey.from_private_bytes(sign_priv)
        else: self.ik_sign = Ed25519PrivateKey.generate()
        self.ik_sign_pub = _pub_bytes(self.ik_sign)
        if dh_priv and len(dh_priv)==32:
            self.ik = X25519PrivateKey.from_private_bytes(dh_priv)
        else: self.ik = X25519PrivateKey.generate()
        self.ik_pub = _pub_bytes(self.ik)
        self.ik_sig = self.ik_sign.sign(self.ik_pub)
        self.spk, self.spk_pub = _newkey()
        self.spk_sig = self.ik_sign.sign(self.spk_pub)
        self.spk_id = 1; self.spk_ts = int(time())
        self.prev_spk = self.prev_spk_pub = None
        self.opks = []; self._opk_id = 0; self.gen_opks(100)
    def gen_opks(self, n):
        for _ in range(n):
            k, pub = _newkey(); self.opks.append((self._opk_id, k, pub)); self._opk_id += 1
    def rotate_spk(self):
        self.prev_spk, self.prev_spk_pub = self.spk, self.spk_pub
        self.spk, self.spk_pub = _newkey()
        self.spk_sig = self.ik_sign.sign(self.spk_pub)
        self.spk_id += 1; self.spk_ts = int(time())
    def bundle(self):
        d = b""
        for oid, _, pub in self.opks: d += pack(">I", oid) + pub
        return self.ik_sign_pub + self.ik_pub + self.spk_pub + self.spk_sig + self.ik_sig + pack(">H", len(self.opks)) + d
    @staticmethod
    def parse_bundle(b):
        ik_s,ik,spk = b[:32],b[32:64],b[64:96]; sig,ik_sig = b[96:160],b[160:224]
        n = unpack(">H", b[224:226])[0]; opks=[]; o=226
        for _ in range(n): opks.append((unpack(">I",b[o:o+4])[0], b[o+4:o+36])); o+=36
        return ik_s, ik, spk, sig, ik_sig, opks
    def initiate(self, bundle_bytes):
        ik_s_b,ik_b,spk_b,sig,ik_sig,opks = X3DH.parse_bundle(bundle_bytes)
        Ed25519PublicKey.from_public_bytes(ik_s_b).verify(ik_sig, ik_b)
        Ed25519PublicKey.from_public_bytes(ik_s_b).verify(sig, spk_b)
        ek,ek_pub = _newkey()
        dh1=_dh(self.ik,spk_b); dh2=_dh(ek,ik_b); dh3=_dh(ek,spk_b)
        km = b"\xff"*32 + dh1 + dh2 + dh3; opk_id=-1
        if opks: opk_id,opk_pub=opks[0]; km+=_dh(ek,opk_pub)
        sk = HKDF(hashes.SHA256(),32,b"\x00"*32,X3DH_INFO).derive(km)
        hdr = self.ik_sign_pub+self.ik_pub+ek_pub+pack(">i",opk_id)+self.ik_sig
        return sk, hdr, ik_s_b, ik_b, spk_b
    def respond(self, hdr):
        ik_s_a,ik_a,ek_a = hdr[:32],hdr[32:64],hdr[64:96]
        opk_id = unpack(">i",hdr[96:100])[0]
        if len(hdr)>=164: Ed25519PublicKey.from_public_bytes(ik_s_a).verify(hdr[100:164],ik_a)
        for spk_priv,spk_pub in [(self.spk,self.spk_pub),(self.prev_spk,self.prev_spk_pub)]:
            if spk_priv is None: continue
            try:
                dh1=_dh(spk_priv,ik_a); dh2=_dh(self.ik,ek_a); dh3=_dh(spk_priv,ek_a)
                km = b"\xff"*32+dh1+dh2+dh3
                if opk_id>=0:
                    opk_priv=None
                    for i,(oid,k,_) in enumerate(self.opks):
                        if oid==opk_id: opk_priv=k; self.opks.pop(i); break
                    if len(self.opks)<20: self.gen_opks(80)
                    if not opk_priv: raise ValueError("unknown OPK")
                    km += _dh(opk_priv,ek_a)
                sk = HKDF(hashes.SHA256(),32,b"\x00"*32,X3DH_INFO).derive(km)
                return sk, ik_s_a, ik_a, spk_priv, spk_pub
            except:
                if spk_priv is self.prev_spk: raise
                continue
        raise ValueError("X3DH: no valid SPK")
    def create_session_alice(self, peer_bundle):
        sk,hdr,_,ik_b,spk_b = self.initiate(peer_bundle)
        return DoubleRatchet.init_alice(sk,spk_b,self.ik_pub,ik_b), hdr
    def create_session_bob(self, x3dh_hdr):
        sk,_,ik_a,spk_used,spk_pub = self.respond(x3dh_hdr)
        return DoubleRatchet.init_bob(sk,(_priv_bytes(spk_used),spk_pub),self.ik_pub,ik_a)
    @property
    def sign_priv(self): return _priv_bytes(self.ik_sign)
    @property
    def dh_priv(self): return _priv_bytes(self.ik)

class SafetyNumber:
    @staticmethod
    def numeric(ik_a, ik_b):
        a,b = sorted([ik_a,ik_b]); h = sha256(a+b).digest(); n = int.from_bytes(h,"big")
        return " ".join(f"{(n//10**(i*5))%100000:05d}" for i in range(12))
    @staticmethod
    def qr_data(ik_a, ik_b):
        a,b = sorted([ik_a,ik_b]); return sha256(b"sn-qr-v1"+a+b).digest()
    @staticmethod
    def fingerprint(ik):
        h = sha256(ik).hexdigest(); return " ".join(h[i:i+4] for i in range(0,32,4))
