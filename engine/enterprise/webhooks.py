"""
BridEngine Feature #97 — Webhook Integration
GitHub/Jira/Notion → chat notifications. Inbound + outbound.
"""
import time, hashlib, os, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class Webhook:
    webhook_id: str
    name: str
    url: str
    chat_id: str
    secret: str = ""
    active: bool = True
    events: List[str] = field(default_factory=list)
    created: float = field(default_factory=time.time)
    deliveries: int = 0
    failures: int = 0

@dataclass
class WebhookDelivery:
    delivery_id: str
    webhook_id: str
    event: str
    payload: Dict
    status: int = 200
    timestamp: float = field(default_factory=time.time)

class WebhookManager:
    def __init__(self):
        self._webhooks: Dict[str, Webhook] = {}
        self._deliveries: List[WebhookDelivery] = []
        self._counter = 0

    @property
    def webhook_count(self) -> int:
        return len(self._webhooks)

    def create(self, name: str, url: str, chat_id: str,
               events: List[str] = None) -> Webhook:
        self._counter += 1
        wid = hashlib.sha256(f"wh:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        secret = hashlib.sha256(os.urandom(32)).hexdigest()[:24]
        wh = Webhook(webhook_id=wid, name=name, url=url, chat_id=chat_id,
                     secret=secret, events=events or ["*"])
        self._webhooks[wid] = wh
        return wh

    def trigger(self, webhook_id: str, event: str, payload: Dict) -> Optional[WebhookDelivery]:
        wh = self._webhooks.get(webhook_id)
        if not wh or not wh.active:
            return None
        if "*" not in wh.events and event not in wh.events:
            return None
        self._counter += 1
        did = hashlib.sha256(f"del:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        delivery = WebhookDelivery(delivery_id=did, webhook_id=webhook_id,
                                   event=event, payload=payload)
        wh.deliveries += 1
        self._deliveries.append(delivery)
        return delivery

    def trigger_failed(self, webhook_id: str, event: str, payload: Dict) -> Optional[WebhookDelivery]:
        wh = self._webhooks.get(webhook_id)
        if not wh or not wh.active:
            return None
        self._counter += 1
        did = hashlib.sha256(f"del:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        delivery = WebhookDelivery(delivery_id=did, webhook_id=webhook_id,
                                   event=event, payload=payload, status=500)
        wh.deliveries += 1
        wh.failures += 1
        self._deliveries.append(delivery)
        return delivery

    def disable(self, webhook_id: str) -> bool:
        wh = self._webhooks.get(webhook_id)
        if wh:
            wh.active = False
            return True
        return False

    def enable(self, webhook_id: str) -> bool:
        wh = self._webhooks.get(webhook_id)
        if wh:
            wh.active = True
            return True
        return False

    def delete(self, webhook_id: str) -> bool:
        if webhook_id in self._webhooks:
            del self._webhooks[webhook_id]
            return True
        return False

    def get_webhook(self, webhook_id: str) -> Optional[Webhook]:
        return self._webhooks.get(webhook_id)

    def get_deliveries(self, webhook_id: str = None, limit: int = 50) -> List[WebhookDelivery]:
        ds = self._deliveries
        if webhook_id:
            ds = [d for d in ds if d.webhook_id == webhook_id]
        return ds[-limit:]

    def get_chat_webhooks(self, chat_id: str) -> List[Webhook]:
        return [w for w in self._webhooks.values() if w.chat_id == chat_id]

    def stats(self) -> dict:
        total_del = sum(w.deliveries for w in self._webhooks.values())
        total_fail = sum(w.failures for w in self._webhooks.values())
        return {'webhooks': self.webhook_count, 'deliveries': total_del, 'failures': total_fail}
