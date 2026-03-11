"""BridEngine Group Crypto — Sender Keys with distribution, rekey."""
import os, hashlib, hmac, struct, logging, time
from typing import Dict, Set, Optional

log = logging.getLogger("crypto.group")

class SenderKeyState:
    def __init__(self, uid: bytes):
        self.uid = uid
        self.chain_key = os.urandom(32)
        self.signing_key = os.urandom(32)
        self.iteration = 0

    def step(self) -> bytes:
        mk = hmac.new(self.chain_key, b"\x01", hashlib.sha256).digest()
        self.chain_key = hmac.new(self.chain_key, b"\x02", hashlib.sha256).digest()
        self.iteration += 1
        return mk

class SenderKeyDistribution:
    def __init__(self, group_id: bytes, uid: bytes, state: SenderKeyState):
        self.group_id = group_id
        self.uid = uid
        self.chain_key = state.chain_key
        self.signing_key = state.signing_key
        self.iteration = state.iteration

    def serialize(self) -> bytes:
        return (self.group_id + self.uid +
                self.chain_key + self.signing_key +
                struct.pack(">I", self.iteration))

    @classmethod
    def deserialize(cls, data: bytes) -> "SenderKeyDistribution":
        gid = data[:16]
        uid = data[16:32]
        ck = data[32:64]
        sk = data[64:96]
        it = struct.unpack(">I", data[96:100])[0]
        state = SenderKeyState(uid)
        state.chain_key = ck
        state.signing_key = sk
        state.iteration = it
        obj = cls(gid, uid, state)
        return obj

class GroupSenderKeys:
    def __init__(self, my_uid: bytes):
        self.my_uid = my_uid
        self.my_states: Dict[bytes, SenderKeyState] = {}
        self.peer_states: Dict[bytes, Dict[bytes, SenderKeyState]] = {}

    def create_distribution(self, group_id: bytes) -> SenderKeyDistribution:
        state = SenderKeyState(self.my_uid)
        self.my_states[group_id] = state
        return SenderKeyDistribution(group_id, self.my_uid, state)

    def process_distribution(self, dist: SenderKeyDistribution):
        gid = dist.group_id
        uid = dist.uid
        state = SenderKeyState(uid)
        state.chain_key = dist.chain_key
        state.signing_key = dist.signing_key
        state.iteration = dist.iteration
        self.peer_states.setdefault(gid, {})[uid] = state

    def encrypt(self, group_id: bytes, plaintext: bytes) -> bytes:
        state = self.my_states.get(group_id)
        if not state:
            raise ValueError("no sender key for group")
        mk = state.step()
        nonce = os.urandom(12)
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        cipher = ChaCha20Poly1305(mk)
        ct = cipher.encrypt(nonce, plaintext, group_id)
        return (self.my_uid + struct.pack(">I", state.iteration) + nonce + ct)

    def decrypt(self, group_id: bytes, data: bytes) -> bytes:
        uid = data[:16]
        iteration = struct.unpack(">I", data[16:20])[0]
        nonce = data[20:32]
        ct = data[32:]
        peers = self.peer_states.get(group_id, {})
        state = peers.get(uid)
        if not state:
            raise ValueError(f"no sender key from {uid.hex()[:8]}")
        while state.iteration < iteration:
            state.step()
        mk = state.step()
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        cipher = ChaCha20Poly1305(mk)
        return cipher.decrypt(nonce, ct, group_id)

    def rekey(self, group_id: bytes) -> SenderKeyDistribution:
        return self.create_distribution(group_id)


# Backward compat alias
GroupSenderKey = GroupSenderKeys


# Backward compat alias
GroupSenderKey = GroupSenderKeys


# Backward compat alias
GroupSenderKey = GroupSenderKeys
