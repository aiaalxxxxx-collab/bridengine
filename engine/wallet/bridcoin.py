"""
BridEngine Feature #31 — BridCoin Wallet
Internal cryptocurrency for mesh economy. Offline transactions.
"""
import os, time, hashlib, hmac as _hmac
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class TxType(Enum):
    TRANSFER = "transfer"
    REWARD = "reward"
    FEE = "fee"
    STAKE = "stake"

class TxState(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"

@dataclass
class Transaction:
    tx_id: str
    sender: str
    receiver: str
    amount: float
    tx_type: TxType = TxType.TRANSFER
    state: TxState = TxState.PENDING
    timestamp: float = field(default_factory=time.time)
    fee: float = 0.0
    signature: bytes = b''

@dataclass
class WalletInfo:
    address: str
    balance: float = 0.0
    staked: float = 0.0
    tx_count: int = 0
    created: float = field(default_factory=time.time)

class BridCoinWallet:
    FEE_RATE = 0.001  # 0.1%
    MIN_STAKE = 10.0

    def __init__(self, seed: bytes = None):
        self._seed = seed or os.urandom(32)
        self._privkey = hashlib.sha256(self._seed).digest()
        self._address = hashlib.sha256(self._privkey).hexdigest()[:20]
        self._balance = 0.0
        self._staked = 0.0
        self._transactions: List[Transaction] = []
        self._pending: List[Transaction] = []
        self._contacts: Dict[str, str] = {}  # name -> address

    @property
    def address(self) -> str:
        return self._address

    @property
    def balance(self) -> float:
        return round(self._balance, 8)

    @property
    def staked(self) -> float:
        return round(self._staked, 8)

    @property
    def available(self) -> float:
        return round(self._balance - self._staked, 8)

    @property
    def tx_count(self) -> int:
        return len(self._transactions)

    def receive(self, amount: float, from_addr: str = "system",
                tx_type: TxType = TxType.TRANSFER) -> Transaction:
        tx_id = hashlib.sha256(f"{from_addr}{self._address}{amount}{time.time()}".encode()
                               + os.urandom(8)).hexdigest()[:16]
        tx = Transaction(tx_id=tx_id, sender=from_addr, receiver=self._address,
                        amount=amount, tx_type=tx_type, state=TxState.CONFIRMED)
        self._balance += amount
        self._transactions.append(tx)
        return tx

    def send(self, to_addr: str, amount: float) -> Optional[Transaction]:
        fee = round(amount * self.FEE_RATE, 8)
        total = amount + fee
        if total > self.available:
            return None
        tx_id = hashlib.sha256(f"{self._address}{to_addr}{amount}{time.time()}".encode()
                               + os.urandom(8)).hexdigest()[:16]
        sig = _hmac.new(self._privkey, tx_id.encode(), hashlib.sha256).digest()
        tx = Transaction(tx_id=tx_id, sender=self._address, receiver=to_addr,
                        amount=amount, fee=fee, state=TxState.CONFIRMED, signature=sig)
        self._balance -= total
        self._transactions.append(tx)
        return tx

    def stake(self, amount: float) -> bool:
        if amount < self.MIN_STAKE or amount > self.available:
            return False
        self._staked += amount
        tx = Transaction(tx_id=hashlib.sha256(os.urandom(16)).hexdigest()[:16],
                        sender=self._address, receiver="stake_pool",
                        amount=amount, tx_type=TxType.STAKE, state=TxState.CONFIRMED)
        self._transactions.append(tx)
        return True

    def unstake(self, amount: float) -> bool:
        if amount > self._staked:
            return False
        self._staked -= amount
        return True

    def verify_tx(self, tx: Transaction) -> bool:
        if not tx.signature:
            return False
        expected = _hmac.new(self._privkey, tx.tx_id.encode(), hashlib.sha256).digest()
        return _hmac.compare_digest(tx.signature, expected)

    def add_contact(self, name: str, address: str):
        self._contacts[name] = address

    def get_contact(self, name: str) -> Optional[str]:
        return self._contacts.get(name)

    def history(self, limit: int = 50) -> List[Transaction]:
        return self._transactions[-limit:]

    def pending(self) -> List[Transaction]:
        return [tx for tx in self._transactions if tx.state == TxState.PENDING]

    def export_info(self) -> WalletInfo:
        return WalletInfo(address=self._address, balance=self._balance,
                         staked=self._staked, tx_count=self.tx_count)

    def backup_seed(self) -> bytes:
        return self._seed
