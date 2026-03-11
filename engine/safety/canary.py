"""BridEngine Canary — Dead Man's Switch.

Auto-alerts trusted contacts if user stops checking in.
3 escalation levels: FRIENDS → EXTENDED → EMERGENCY.
Integrates with engine.net mesh for offline delivery.
"""
import time, asyncio, json, struct, hashlib, os
from typing import List, Optional, Callable, Dict

class CanaryState:
    ARMED = "armed"
    DISARMED = "disarmed"
    TRIGGERED = "triggered"
    PAUSED = "paused"

class EscalationLevel:
    NONE = 0
    FRIENDS = 1
    EXTENDED = 2
    EMERGENCY = 3

class CanaryConfig:
    def __init__(self, interval_hours=72, escalation_hours=168,
                 emergency_hours=336, alert_message="",
                 emergency_message="", include_gps=True,
                 proof_of_life_required=False, auto_arm_on_start=True):
        self.interval_hours = interval_hours
        self.escalation_hours = escalation_hours
        self.emergency_hours = emergency_hours
        self.alert_message = alert_message or "I have not checked in. Automated alert."
        self.emergency_message = emergency_message or "EMERGENCY: User missing for extended period."
        self.include_gps = include_gps
        self.proof_of_life_required = proof_of_life_required
        self.auto_arm_on_start = auto_arm_on_start

    def to_dict(self):
        return {k: getattr(self, k) for k in (
            'interval_hours', 'escalation_hours', 'emergency_hours',
            'alert_message', 'emergency_message', 'include_gps',
            'proof_of_life_required', 'auto_arm_on_start')}

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


class Canary:
    """Dead Man's Switch — alerts contacts when you go silent.

    Usage:
        canary = Canary(send_fn=mesh.send_alert)
        canary.add_trusted(peer_id, "Call my family")
        canary.arm()
        # ... periodically:
        canary.check_in()
    """

    def __init__(self, config=None, send_fn=None,
                 get_location_fn=None, storage_fn=None):
        self.config = config or CanaryConfig()
        self._send = send_fn
        self._get_location = get_location_fn
        self._state = CanaryState.DISARMED
        self._last_check_in = time.time()
        self._armed_at = 0.0
        self._trigger_count = 0
        self._escalation_level = EscalationLevel.NONE
        self._trusted_contacts: List[bytes] = []
        self._pre_written: Dict[bytes, str] = {}
        self._proof_challenge = None

    # ── Properties ──────────────────────────────────────
    @property
    def state(self): return self._state
    @property
    def last_check_in(self): return self._last_check_in
    @property
    def hours_since_check_in(self):
        return (time.time() - self._last_check_in) / 3600
    @property
    def trusted_contacts(self): return list(self._trusted_contacts)
    @property
    def is_armed(self): return self._state == CanaryState.ARMED
    @property
    def is_triggered(self): return self._state == CanaryState.TRIGGERED
    @property
    def escalation_level(self): return self._escalation_level

    # ── Trusted Contacts ────────────────────────────────
    def add_trusted(self, peer_id, custom_message=""):
        if peer_id not in self._trusted_contacts:
            self._trusted_contacts.append(peer_id)
        if custom_message:
            self._pre_written[peer_id] = custom_message

    def remove_trusted(self, peer_id):
        if peer_id in self._trusted_contacts:
            self._trusted_contacts.remove(peer_id)
        self._pre_written.pop(peer_id, None)

    # ── Arm / Disarm / Pause ────────────────────────────
    def arm(self):
        self._state = CanaryState.ARMED
        self._armed_at = time.time()
        self._last_check_in = time.time()
        self._escalation_level = EscalationLevel.NONE

    def disarm(self):
        self._state = CanaryState.DISARMED
        self._escalation_level = EscalationLevel.NONE

    def pause(self, hours=24):
        self._state = CanaryState.PAUSED
        self._last_check_in = time.time() + hours * 3600

    # ── Check-in ────────────────────────────────────────
    def check_in(self):
        if self._state == CanaryState.DISARMED:
            return False
        self._last_check_in = time.time()
        was_triggered = self._state == CanaryState.TRIGGERED
        self._state = CanaryState.ARMED
        self._escalation_level = EscalationLevel.NONE
        self._proof_challenge = None
        if self._send:
            hb = _encode_heartbeat(self._last_check_in)
            for p in self._trusted_contacts:
                try: self._send(p, 0xCA, hb)
                except: pass
        return was_triggered

    # ── Proof of Life ───────────────────────────────────
    def generate_proof_challenge(self):
        self._proof_challenge = hashlib.sha256(
            os.urandom(16)).hexdigest()[:8]
        return self._proof_challenge

    def verify_proof(self, response):
        if not self._proof_challenge:
            return False
        ok = response.strip().lower() == self._proof_challenge.lower()
        if ok:
            self.check_in()
        return ok

    # ── Monitor Loop ────────────────────────────────────
    async def start_monitor(self):
        if self.config.auto_arm_on_start:
            self.arm()
        while True:
            try: await asyncio.sleep(3600)
            except asyncio.CancelledError: break
            self.tick()

    def tick(self):
        """Check timer & escalate. Call periodically."""
        if self._state not in (CanaryState.ARMED, CanaryState.TRIGGERED):
            return None
        h = self.hours_since_check_in
        c = self.config
        if h >= c.emergency_hours and self._escalation_level < EscalationLevel.EMERGENCY:
            self._escalation_level = EscalationLevel.EMERGENCY
            self._trigger(3); return 3
        elif h >= c.escalation_hours and self._escalation_level < EscalationLevel.EXTENDED:
            self._escalation_level = EscalationLevel.EXTENDED
            self._trigger(2); return 2
        elif h >= c.interval_hours and self._escalation_level < EscalationLevel.FRIENDS:
            self._escalation_level = EscalationLevel.FRIENDS
            self._trigger(1); return 1
        return None

    def _trigger(self, level):
        self._state = CanaryState.TRIGGERED
        self._trigger_count += 1
        loc = None
        if self.config.include_gps and self._get_location:
            try: loc = self._get_location()
            except: pass
        if not self._send:
            return
        for p in self._trusted_contacts:
            msg = self._pre_written.get(
                p, self.config.alert_message if level < 3
                else self.config.emergency_message)
            try:
                payload = _encode_alert(
                    self._last_check_in, level, msg,
                    loc, self._trigger_count)
                self._send(p, 0xCB, payload)
            except: pass

    # ── Serialization ───────────────────────────────────
    def state_dict(self):
        return {
            'state': self._state,
            'last_check_in': self._last_check_in,
            'armed_at': self._armed_at,
            'trigger_count': self._trigger_count,
            'escalation_level': self._escalation_level,
            'trusted_contacts': [c.hex() for c in self._trusted_contacts],
            'pre_written': {k.hex(): v for k, v in self._pre_written.items()},
            'config': self.config.to_dict(),
        }

    def load_state(self, d):
        self._state = d.get('state', CanaryState.DISARMED)
        self._last_check_in = d.get('last_check_in', time.time())
        self._armed_at = d.get('armed_at', 0)
        self._trigger_count = d.get('trigger_count', 0)
        self._escalation_level = d.get('escalation_level', 0)
        self._trusted_contacts = [
            bytes.fromhex(c) for c in d.get('trusted_contacts', [])]
        self._pre_written = {
            bytes.fromhex(k): v for k, v in d.get('pre_written', {}).items()}
        if 'config' in d:
            self.config = CanaryConfig.from_dict(d['config'])


# ── Wire Protocol Helpers ───────────────────────────────
def _encode_heartbeat(ts):
    return struct.pack('>d', ts)

def _decode_heartbeat(data):
    return struct.unpack('>d', data[:8])[0]

def _encode_alert(last_seen, level, message, location=None, trigger_count=0):
    msg_bytes = message.encode('utf-8')[:1024]
    lat, lon, has = (location[0], location[1], 1) if location else (0.0, 0.0, 0)
    return struct.pack('>dBHBffH', last_seen, level, trigger_count,
                       has, lat, lon, len(msg_bytes)) + msg_bytes

def _decode_alert(data):
    ls, lv, tc, hl, la, lo, ml = struct.unpack('>dBHBffH', data[:22])
    return {
        'last_seen': ls, 'level': lv, 'trigger_count': tc,
        'location': (la, lo) if hl else None,
        'message': data[22:22+ml].decode('utf-8'),
    }
