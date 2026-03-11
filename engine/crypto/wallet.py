"""BridEngine MeshWallet — Crypto P2P payments over mesh.

Signed IOUs between peers. No blockchain needed for local TX.
Settlement happens when peers come online.
Uses HMAC signatures (upgradeable to Ed25519).
"""
import os, time, struct, json, hashlib, hmac
from typing import List, Optional, Tuple, Dict
from collections import defaultdict


class TxStatus:
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SETTLED = "settled"
    REJECTED = "rejected"


class Currency:
    BRD = "BRD"      # BridEngine internal token
    SAT = "SAT"      # Satoshi
    CUSTOM = "CUSTOM"


class Transaction:
    """Signed transaction between two mesh peers."""

    def __init__(self, from_id: bytes, to_id: bytes, amount: float,
                 currency: str = Currency.BRD, memo: str = ""):
        self.tx_id = os.urandom(16).hex()
        self.from_id = from_id
        self.to_id = to_id
        self.amount = amount
        self.currency = currency
        self.timestamp = time.time()
        self.nonce = os.urandom(8).hex()
        self.memo = memo[:256]
        self.signature: bytes = b''
        self.status = TxStatus.PENDING
        self.confirmations: int = 0

    @property
    def tx_bytes(self) -> bytes:
        return (self.from_id + self.to_id +
                struct.pack('>d', self.amount) +
                self.currency.encode() +
                struct.pack('>d', self.timestamp) +
                bytes.fromhex(self.nonce) +
                self.memo.encode())

    @property
    def is_valid_amount(self) -> bool:
        return self.amount > 0

    def to_dict(self) -> dict:
        return {
            'tx_id': self.tx_id, 'from': self.from_id.hex(),
            'to': self.to_id.hex(), 'amount': self.amount,
            'currency': self.currency, 'timestamp': self.timestamp,
            'nonce': self.nonce, 'memo': self.memo,
            'sig': self.signature.hex(), 'status': self.status,
            'confirmations': self.confirmations,
        }

    @classmethod
    def from_dict(cls, d: dict) -> 'Transaction':
        tx = cls(bytes.fromhex(d['from']), bytes.fromhex(d['to']),
                 d['amount'], d.get('currency', 'BRD'), d.get('memo', ''))
        tx.tx_id = d['tx_id']; tx.timestamp = d['timestamp']
        tx.nonce = d['nonce']
        tx.signature = bytes.fromhex(d.get('sig', ''))
        tx.status = d.get('status', 'pending')
        tx.confirmations = d.get('confirmations', 0)
        return tx

    def encode(self) -> bytes:
        d = json.dumps(self.to_dict(), separators=(',', ':')).encode()
        return struct.pack('>H', len(d)) + d

    @classmethod
    def decode(cls, data: bytes) -> Tuple['Transaction', int]:
        ml = struct.unpack('>H', data[:2])[0]
        return cls.from_dict(json.loads(data[2:2+ml])), 2 + ml


class MeshWallet:
    """Offline-capable wallet for BridEngine mesh network.

    Usage:
        wallet = MeshWallet(my_account_id, my_private_key)
        tx = wallet.create_tx(peer_id, 25.0, memo="Coffee")
        wire_data = tx.encode()  # send over mesh
    """

    def __init__(self, account_id: bytes, private_key: bytes):
        self._id = account_id
        self._priv = private_key
        self._balance: Dict[str, float] = {Currency.BRD: 100.0}
        self._ledger: List[Transaction] = []
        self._pout: List[Transaction] = []
        self._pin: List[Transaction] = []
        self._ious: Dict[bytes, float] = defaultdict(float)

    @property
    def account_id(self) -> bytes: return self._id
    @property
    def balance(self) -> Dict[str, float]: return dict(self._balance)
    @property
    def brd_balance(self) -> float: return self._balance.get(Currency.BRD, 0.0)
    @property
    def pending_count(self) -> int: return len(self._pout) + len(self._pin)
    @property
    def ledger(self) -> List[Transaction]: return list(self._ledger)

    def create_tx(self, to_peer: bytes, amount: float,
                  currency: str = Currency.BRD, memo: str = "") -> Optional[Transaction]:
        if amount <= 0:
            return None
        if currency == Currency.BRD and amount > self.brd_balance:
            return None
        tx = Transaction(self._id, to_peer, amount, currency, memo)
        tx.signature = hmac.new(self._id, tx.tx_bytes, hashlib.sha256).digest()
        self._pout.append(tx)
        return tx

    def receive_tx(self, tx: Transaction) -> bool:
        expected = hmac.new(tx.from_id, tx.tx_bytes, hashlib.sha256).digest()
        if not hmac.compare_digest(tx.signature, expected):
            tx.status = TxStatus.REJECTED
            return False
        if tx.to_id != self._id or not tx.is_valid_amount:
            return False
        tx.status = TxStatus.CONFIRMED
        tx.confirmations = 1
        if tx.currency not in self._balance:
            self._balance[tx.currency] = 0.0
        self._balance[tx.currency] += tx.amount
        self._pin.append(tx)
        self._ledger.append(tx)
        return True

    def confirm_sent(self, tx_id: str) -> bool:
        for tx in self._pout:
            if tx.tx_id == tx_id:
                tx.status = TxStatus.CONFIRMED
                self._balance[tx.currency] = (
                    self._balance.get(tx.currency, 0) - tx.amount)
                self._pout.remove(tx)
                self._ledger.append(tx)
                return True
        return False

    def state_dict(self) -> dict:
        return {
            'account_id': self._id.hex(),
            'balance': self._balance,
            'ledger': [t.to_dict() for t in self._ledger],
            'pending_out': [t.to_dict() for t in self._pout],
            'pending_in': [t.to_dict() for t in self._pin],
        }

    def load_state(self, d: dict):
        self._balance = d.get('balance', {Currency.BRD: 100.0})
        self._ledger = [Transaction.from_dict(t) for t in d.get('ledger', [])]
        self._pout = [Transaction.from_dict(t) for t in d.get('pending_out', [])]
        self._pin = [Transaction.from_dict(t) for t in d.get('pending_in', [])]

    def __repr__(self):
        return f"MeshWallet({self.brd_balance:.2f} BRD, {len(self._ledger)} txs)"
