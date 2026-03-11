"""
BridEngine Feature #63 — Lightning Network
Instant BTC micro-payments via payment channels.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class PaymentChannel:
    channel_id: str
    peer_a: str
    peer_b: str
    capacity: float
    balance_a: float
    balance_b: float
    state: str = "open"
    created: float = field(default_factory=time.time)

@dataclass
class LightningInvoice:
    invoice_id: str
    payee: str
    amount: float
    memo: str = ""
    paid: bool = False
    created: float = field(default_factory=time.time)
    expires: float = 0.0

@dataclass
class LightningPayment:
    payment_id: str
    sender: str
    receiver: str
    amount: float
    hops: int = 1
    fee: float = 0.0
    timestamp: float = field(default_factory=time.time)

class LightningNode:
    def __init__(self, node_id: str = ""):
        self._node_id = node_id or hashlib.sha256(os.urandom(32)).hexdigest()[:16]
        self._channels: Dict[str, PaymentChannel] = {}
        self._invoices: Dict[str, LightningInvoice] = {}
        self._payments: List[LightningPayment] = []
        self._balance = 0.0
        self._fee_rate = 0.001

    @property
    def node_id(self) -> str:
        return self._node_id

    @property
    def channel_count(self) -> int:
        return len(self._channels)

    @property
    def balance(self) -> float:
        return self._balance

    def set_balance(self, amount: float):
        self._balance = amount

    def open_channel(self, peer: str, capacity: float) -> Optional[PaymentChannel]:
        if capacity <= 0 or self._balance < capacity:
            return None
        cid = hashlib.sha256(f"{self._node_id}:{peer}:{time.time()}".encode()).hexdigest()[:12]
        ch = PaymentChannel(
            channel_id=cid, peer_a=self._node_id, peer_b=peer,
            capacity=capacity, balance_a=capacity, balance_b=0.0
        )
        self._channels[cid] = ch
        self._balance -= capacity
        return ch

    def close_channel(self, channel_id: str) -> bool:
        ch = self._channels.get(channel_id)
        if not ch or ch.state != "open":
            return False
        self._balance += ch.balance_a
        ch.state = "closed"
        return True

    def create_invoice(self, amount: float, memo: str = "", ttl: float = 3600) -> LightningInvoice:
        iid = hashlib.sha256(f"inv:{self._node_id}:{time.time()}".encode()).hexdigest()[:16]
        inv = LightningInvoice(
            invoice_id=iid, payee=self._node_id, amount=amount,
            memo=memo, expires=time.time() + ttl
        )
        self._invoices[iid] = inv
        return inv

    def pay_invoice(self, invoice_id: str, channel_id: str) -> Optional[LightningPayment]:
        inv = self._invoices.get(invoice_id)
        ch = self._channels.get(channel_id)
        if not inv or not ch or ch.state != "open":
            return None
        if inv.paid or time.time() > inv.expires:
            return None
        fee = inv.amount * self._fee_rate
        total = inv.amount + fee
        if ch.balance_a < total:
            return None
        ch.balance_a -= total
        ch.balance_b += inv.amount
        inv.paid = True
        pid = hashlib.sha256(f"pay:{time.time()}".encode()).hexdigest()[:12]
        payment = LightningPayment(
            payment_id=pid, sender=self._node_id, receiver=inv.payee,
            amount=inv.amount, fee=fee
        )
        self._payments.append(payment)
        return payment

    def send_payment(self, channel_id: str, amount: float, receiver: str) -> Optional[LightningPayment]:
        ch = self._channels.get(channel_id)
        if not ch or ch.state != "open" or ch.balance_a < amount:
            return None
        fee = amount * self._fee_rate
        ch.balance_a -= (amount + fee)
        ch.balance_b += amount
        pid = hashlib.sha256(f"pay:{time.time()}".encode()).hexdigest()[:12]
        payment = LightningPayment(
            payment_id=pid, sender=self._node_id, receiver=receiver, amount=amount, fee=fee
        )
        self._payments.append(payment)
        return payment

    def get_channel(self, channel_id: str) -> Optional[PaymentChannel]:
        return self._channels.get(channel_id)

    def list_channels(self, state: str = None) -> List[PaymentChannel]:
        chs = list(self._channels.values())
        if state:
            chs = [c for c in chs if c.state == state]
        return chs

    def get_payments(self, limit: int = 50) -> List[LightningPayment]:
        return self._payments[-limit:]

    def total_capacity(self) -> float:
        return sum(c.capacity for c in self._channels.values() if c.state == "open")

    def stats(self) -> dict:
        return {
            'channels': self.channel_count,
            'payments': len(self._payments),
            'capacity': self.total_capacity(),
            'volume': sum(p.amount for p in self._payments),
        }
