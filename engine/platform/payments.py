"""Boss 42: BRIDPAY P2P."""
import time
import hashlib
import secrets
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class PaymentError(Exception):
    pass


class InsufficientFunds(PaymentError):
    pass


class Currency(Enum):
    BRIDCOIN = "BRC"
    TON = "TON"
    BTC = "BTC"
    USDT = "USDT"


class TxStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


@dataclass
class Wallet:
    user_id: int
    public_key: bytes = b""
    _balances: Dict[str, float] = field(default_factory=dict)

    def balance(self, currency: Currency = Currency.BRIDCOIN) -> float:
        return self._balances.get(currency.value, 0.0)

    def deposit(self, amount: float, currency: Currency = Currency.BRIDCOIN):
        cur = currency.value
        self._balances[cur] = self._balances.get(cur, 0.0) + amount

    def withdraw(self, amount: float, currency: Currency = Currency.BRIDCOIN) -> bool:
        cur = currency.value
        bal = self._balances.get(cur, 0.0)
        if bal < amount:
            return False
        self._balances[cur] = bal - amount
        return True

    @property
    def has_funds(self) -> bool:
        return any(v > 0 for v in self._balances.values())


@dataclass
class Transaction:
    tx_id: str
    sender_id: int
    receiver_id: int
    amount: float
    currency: Currency = Currency.BRIDCOIN
    status: TxStatus = TxStatus.PENDING
    description: str = ""
    timestamp: float = field(default_factory=time.time)
    is_offline: bool = False


class PaymentSystem:
    def __init__(self):
        self._wallets: Dict[int, Wallet] = {}
        self._transactions: List[Transaction] = []

    def create_wallet(self, user_id: int) -> Wallet:
        key = secrets.token_bytes(32)
        w = Wallet(user_id=user_id, public_key=key)
        self._wallets[user_id] = w
        return w

    def get_wallet(self, user_id: int) -> Optional[Wallet]:
        return self._wallets.get(user_id)

    def transfer(self, sender_id: int, receiver_id: int, amount: float,
                 currency: Currency = Currency.BRIDCOIN,
                 description: str = "", offline: bool = False) -> Transaction:
        sender = self._wallets.get(sender_id)
        receiver = self._wallets.get(receiver_id)
        if not sender or not receiver:
            raise PaymentError("Wallet not found")
        if not sender.withdraw(amount, currency):
            raise InsufficientFunds(f"Need {amount} {currency.value}")
        receiver.deposit(amount, currency)
        tx = Transaction(
            tx_id=secrets.token_hex(16),
            sender_id=sender_id, receiver_id=receiver_id,
            amount=amount, currency=currency,
            status=TxStatus.CONFIRMED, description=description,
            is_offline=offline
        )
        self._transactions.append(tx)
        return tx

    def get_history(self, user_id: int) -> List[Transaction]:
        return [t for t in self._transactions
                if t.sender_id == user_id or t.receiver_id == user_id]

    @property
    def transaction_count(self) -> int:
        return len(self._transactions)