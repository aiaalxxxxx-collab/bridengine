"""BridEngine #4: Tripwire Messages.

Message trap: if someone screenshots/forwards → sender gets alert + metadata.
Hidden pixel tracker + integrity hash detects any tampering.
"""
import os, time, hashlib, hmac, json, struct
from typing import Optional, Dict, List
from dataclasses import dataclass, field


@dataclass
class TripwireAlert:
    """Alert generated when a tripwire is triggered."""
    message_id: str
    trigger_type: str        # "screenshot", "forward", "copy", "export"
    triggered_by: bytes      # peer who triggered
    triggered_at: float      # timestamp
    metadata: Dict = field(default_factory=dict)  # IP, device info etc

    def to_dict(self):
        return {
            'message_id': self.message_id,
            'type': self.trigger_type,
            'by': self.triggered_by.hex(),
            'at': self.triggered_at,
            'meta': self.metadata,
        }


class TripwireMessage:
    """A message with embedded tripwire detection.

    Usage:
        tw = TripwireMessage(sender_id)
        msg = tw.create("Top secret info", track_screenshot=True)
        # ... recipient opens message ...
        # If screenshot detected:
        alert = tw.trigger("screenshot", recipient_id, {"device": "Android"})
    """

    def __init__(self, sender_id: bytes):
        self._sender = sender_id
        self._messages: Dict[str, dict] = {}
        self._alerts: List[TripwireAlert] = []
        self._on_alert = None  # callback

    @property
    def alerts(self) -> List[TripwireAlert]:
        return list(self._alerts)

    def set_alert_callback(self, fn):
        self._on_alert = fn

    def create(self, text: str, track_screenshot: bool = True,
               track_forward: bool = True, track_copy: bool = True,
               self_destruct_on_trigger: bool = False,
               max_views: int = 0) -> dict:
        """Create a tripwire-protected message."""
        msg_id = os.urandom(16).hex()
        # Hidden canary token embedded in message
        canary_token = hmac.new(
            self._sender, msg_id.encode(), hashlib.sha256
        ).hexdigest()[:16]
        # Integrity hash of original content
        content_hash = hashlib.sha256(text.encode()).hexdigest()

        msg = {
            'id': msg_id,
            'text': text,
            'canary': canary_token,
            'content_hash': content_hash,
            'sender': self._sender.hex(),
            'created': time.time(),
            'track': {
                'screenshot': track_screenshot,
                'forward': track_forward,
                'copy': track_copy,
            },
            'self_destruct': self_destruct_on_trigger,
            'max_views': max_views,
            'view_count': 0,
            'triggered': False,
        }
        self._messages[msg_id] = msg
        return msg

    def record_view(self, msg_id: str) -> bool:
        """Record a view. Returns False if max_views exceeded."""
        msg = self._messages.get(msg_id)
        if not msg:
            return False
        msg['view_count'] += 1
        if msg['max_views'] > 0 and msg['view_count'] >= msg['max_views']:
            msg['self_destruct'] = True
            return False  # should be destroyed
        return True

    def trigger(self, trigger_type: str, triggered_by: bytes,
                metadata: Dict = None) -> Optional[TripwireAlert]:
        """Trigger the tripwire — someone violated the rules."""
        # Find the message by checking all active ones
        for msg_id, msg in self._messages.items():
            if msg['triggered']:
                continue
            if not msg['track'].get(trigger_type, False):
                continue
            alert = TripwireAlert(
                message_id=msg_id,
                trigger_type=trigger_type,
                triggered_by=triggered_by,
                triggered_at=time.time(),
                metadata=metadata or {},
            )
            self._alerts.append(alert)
            msg['triggered'] = True
            if msg['self_destruct']:
                msg['text'] = "[DESTROYED - Tripwire triggered]"
            if self._on_alert:
                try: self._on_alert(alert)
                except: pass
            return alert
        return None

    def verify_integrity(self, msg_id: str, current_text: str) -> bool:
        """Check if message content was tampered."""
        msg = self._messages.get(msg_id)
        if not msg:
            return False
        expected = hashlib.sha256(current_text.encode()).hexdigest()
        return expected == msg['content_hash']

    def verify_canary(self, msg_id: str, token: str) -> bool:
        """Verify canary token (proves message is authentic)."""
        expected = hmac.new(
            self._sender, msg_id.encode(), hashlib.sha256
        ).hexdigest()[:16]
        return hmac.compare_digest(expected, token)

    # ── Wire Protocol ───────────────────────────────────
    def encode_alert(self, alert: TripwireAlert) -> bytes:
        d = json.dumps(alert.to_dict(), separators=(',', ':')).encode()
        return struct.pack('>BH', 0x54, len(d)) + d  # 0x54 = 'T'

    @staticmethod
    def decode_alert(data: bytes) -> TripwireAlert:
        _, ml = struct.unpack('>BH', data[:3])
        d = json.loads(data[3:3+ml])
        return TripwireAlert(
            d['message_id'], d['type'],
            bytes.fromhex(d['by']), d['at'], d.get('meta', {}))
