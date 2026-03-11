"""
BridEngine Feature #53 — Webhook System
Event-driven webhooks. Push notifications to external services.
"""
import os, time, hashlib, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import Enum

class WebhookEvent(Enum):
    MESSAGE_NEW = "message.new"
    MESSAGE_EDIT = "message.edit"
    MESSAGE_DELETE = "message.delete"
    USER_JOIN = "user.join"
    USER_LEAVE = "user.leave"
    CALL_START = "call.start"
    CALL_END = "call.end"
    FILE_SHARED = "file.shared"
    PAYMENT = "payment"

class WebhookState(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    FAILED = "failed"
    DISABLED = "disabled"

@dataclass
class Webhook:
    webhook_id: str
    url: str
    events: List[WebhookEvent]
    secret: str
    state: WebhookState = WebhookState.ACTIVE
    created: float = field(default_factory=time.time)
    last_triggered: float = 0.0
    trigger_count: int = 0
    fail_count: int = 0
    max_retries: int = 3

@dataclass
class WebhookPayload:
    event: WebhookEvent
    data: dict
    timestamp: float = field(default_factory=time.time)
    signature: str = ""

class WebhookManager:
    def __init__(self):
        self._webhooks: Dict[str, Webhook] = {}
        self._queue: List[WebhookPayload] = []
        self._delivered: List[WebhookPayload] = []
        self._total_triggered = 0
        self._total_failed = 0
        self._interceptors: Dict[str, Callable] = {}

    @property
    def webhook_count(self) -> int:
        return len(self._webhooks)

    @property
    def queue_size(self) -> int:
        return len(self._queue)

    @property
    def total_triggered(self) -> int:
        return self._total_triggered

    def register(self, url: str, events: List[WebhookEvent]) -> Webhook:
        wid = hashlib.sha256(f"{url}{time.time()}".encode()).hexdigest()[:12]
        secret = hashlib.sha256(os.urandom(32)).hexdigest()[:24]
        wh = Webhook(webhook_id=wid, url=url, events=events, secret=secret)
        self._webhooks[wid] = wh
        return wh

    def remove(self, webhook_id: str) -> bool:
        if webhook_id in self._webhooks:
            del self._webhooks[webhook_id]
            return True
        return False

    def pause(self, webhook_id: str) -> bool:
        wh = self._webhooks.get(webhook_id)
        if wh:
            wh.state = WebhookState.PAUSED
            return True
        return False

    def resume(self, webhook_id: str) -> bool:
        wh = self._webhooks.get(webhook_id)
        if wh and wh.state == WebhookState.PAUSED:
            wh.state = WebhookState.ACTIVE
            return True
        return False

    def trigger(self, event: WebhookEvent, data: dict) -> int:
        triggered = 0
        for wh in self._webhooks.values():
            if wh.state != WebhookState.ACTIVE:
                continue
            if event not in wh.events:
                continue
            sig = hashlib.sha256(f"{wh.secret}{json.dumps(data, default=str)}".encode()).hexdigest()[:16]
            payload = WebhookPayload(event=event, data=data, signature=sig)
            if wh.webhook_id in self._interceptors:
                self._interceptors[wh.webhook_id](payload)
            wh.trigger_count += 1
            wh.last_triggered = time.time()
            self._delivered.append(payload)
            triggered += 1
        self._total_triggered += triggered
        return triggered

    def set_interceptor(self, webhook_id: str, fn: Callable):
        self._interceptors[webhook_id] = fn

    def get_webhook(self, webhook_id: str) -> Optional[Webhook]:
        return self._webhooks.get(webhook_id)

    def list_webhooks(self) -> List[Webhook]:
        return list(self._webhooks.values())

    def get_deliveries(self, limit: int = 50) -> List[WebhookPayload]:
        return self._delivered[-limit:]

    def stats(self) -> dict:
        return {
            'webhooks': self.webhook_count,
            'triggered': self._total_triggered,
            'failed': self._total_failed,
            'delivered': len(self._delivered),
        }
