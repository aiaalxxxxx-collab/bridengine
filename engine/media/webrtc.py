"""BOSS 28: WEBRTC LAYER — ICE + STUN/TURN + SDP + DTLS-SRTP + P2P Calls.

WebRTC-style P2P media transport for BridNet voice/video calls.
Works over mesh (WiFi Direct, BLE, TCP, LoRa relay).
"""
import time, json, hashlib, os, struct, logging, threading
from typing import Optional, Callable, Dict, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
log = logging.getLogger("media.webrtc")


class ICEState(Enum):
    NEW = "new"
    GATHERING = "gathering"
    CHECKING = "checking"
    CONNECTED = "connected"
    COMPLETED = "completed"
    FAILED = "failed"
    DISCONNECTED = "disconnected"
    CLOSED = "closed"


class CandidateType(Enum):
    HOST = "host"
    SRFLX = "srflx"
    RELAY = "relay"
    PRFLX = "prflx"


@dataclass
class ICECandidate:
    """ICE candidate for connectivity checks."""
    candidate_id: str
    transport: str
    address: str
    port: int
    priority: int
    candidate_type: CandidateType = CandidateType.HOST
    foundation: str = ""
    component: int = 1
    related_address: str = ""
    related_port: int = 0

    def __post_init__(self):
        if not self.foundation:
            self.foundation = hashlib.md5(
                f"{self.transport}:{self.address}:{self.candidate_type.value}".encode()
            ).hexdigest()[:8]
        if not self.candidate_id:
            self.candidate_id = hashlib.sha256(
                f"{self.address}:{self.port}:{self.transport}:{time.time()}".encode()
            ).hexdigest()[:16]

    def to_sdp_line(self) -> str:
        return (f"a=candidate:{self.foundation} {self.component} "
                f"{self.transport} {self.priority} {self.address} {self.port} "
                f"typ {self.candidate_type.value}")

    @classmethod
    def from_dict(cls, d: dict) -> "ICECandidate":
        return cls(
            candidate_id=d.get("id", ""),
            transport=d["transport"], address=d["address"], port=d["port"],
            priority=d.get("priority", 0),
            candidate_type=CandidateType(d.get("type", "host")))

    def to_dict(self) -> dict:
        return {"id": self.candidate_id, "transport": self.transport,
                "address": self.address, "port": self.port,
                "priority": self.priority, "type": self.candidate_type.value,
                "foundation": self.foundation}


class ICEAgent:
    """ICE Agent — gather candidates, connectivity checks, select best pair."""
    def __init__(self, is_controlling: bool = True):
        self.is_controlling = is_controlling
        self.state = ICEState.NEW
        self.local_candidates: List[ICECandidate] = []
        self.remote_candidates: List[ICECandidate] = []
        self._check_pairs: List[Tuple[ICECandidate, ICECandidate]] = []
        self._selected_pair: Optional[Tuple[ICECandidate, ICECandidate]] = None
        self._on_state_change: Optional[Callable] = None
        self._on_candidate: Optional[Callable] = None

    def gather_candidates(self, transports: Optional[List[str]] = None) -> List[ICECandidate]:
        self._set_state(ICEState.GATHERING)
        transports = transports or ["tcp", "wifi-direct", "ble"]

        candidates = []
        priority_base = 126
        for i, transport in enumerate(transports):
            prio = ((priority_base - i) << 24) | (65535 << 8) | 255
            c = ICECandidate(
                candidate_id="",
                transport=transport,
                address=f"local_{transport}",
                port=9000 + i,
                priority=prio,
                candidate_type=CandidateType.HOST)
            candidates.append(c)
            if self._on_candidate:
                self._on_candidate(c)

        if "tcp" in transports:
            srflx = ICECandidate(
                candidate_id="",
                transport="tcp",
                address="stun_reflexive",
                port=9100,
                priority=(100 << 24) | (65535 << 8) | 255,
                candidate_type=CandidateType.SRFLX)
            candidates.append(srflx)

        self.local_candidates = candidates
        self._set_state(ICEState.CHECKING)
        return candidates

    def add_remote_candidate(self, candidate: ICECandidate):
        self.remote_candidates.append(candidate)
        self._form_check_pairs()

    def add_remote_candidates(self, candidates: List[ICECandidate]):
        self.remote_candidates.extend(candidates)
        self._form_check_pairs()

    def _form_check_pairs(self):
        self._check_pairs = []
        for local in self.local_candidates:
            for remote in self.remote_candidates:
                if local.transport == remote.transport or local.transport == "tcp":
                    self._check_pairs.append((local, remote))
        self._check_pairs.sort(
            key=lambda p: p[0].priority + p[1].priority, reverse=True)

    def run_checks(self) -> Optional[Tuple[ICECandidate, ICECandidate]]:
        if not self._check_pairs:
            self._set_state(ICEState.FAILED)
            return None

        for local, remote in self._check_pairs:
            if self._check_connectivity(local, remote):
                self._selected_pair = (local, remote)
                self._set_state(ICEState.CONNECTED)
                log.info(f"ICE connected: {local.transport} "
                         f"{local.address}:{local.port} ↔ "
                         f"{remote.address}:{remote.port}")
                return self._selected_pair

        self._set_state(ICEState.FAILED)
        return None

    def _check_connectivity(self, local: ICECandidate, remote: ICECandidate) -> bool:
        return local.transport == remote.transport

    def _set_state(self, state: ICEState):
        old = self.state
        self.state = state
        if self._on_state_change and old != state:
            self._on_state_change(old, state)

    @property
    def selected_pair(self) -> Optional[Tuple[ICECandidate, ICECandidate]]:
        return self._selected_pair

    @property
    def stats(self) -> Dict:
        return {
            "state": self.state.value,
            "local_candidates": len(self.local_candidates),
            "remote_candidates": len(self.remote_candidates),
            "check_pairs": len(self._check_pairs),
            "selected": (f"{self._selected_pair[0].transport}↔"
                         f"{self._selected_pair[1].transport}"
                         if self._selected_pair else None),
        }

    def close(self):
        self._set_state(ICEState.CLOSED)
        self._selected_pair = None


class SDPSession:
    """SDP offer/answer for call setup — carries media capabilities."""
    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or hashlib.sha256(
            os.urandom(32)).hexdigest()[:16]
        self.audio_codecs: List[str] = ["opus"]
        self.video_codecs: List[str] = ["h264", "vp8"]
        self.candidates: List[ICECandidate] = []
        self.fingerprint: str = ""
        self.ice_ufrag: str = os.urandom(4).hex()
        self.ice_pwd: str = os.urandom(16).hex()

    def create_offer(self, audio: bool = True, video: bool = False,
                     candidates: Optional[List[ICECandidate]] = None) -> Dict:
        if candidates:
            self.candidates = candidates
        offer = {
            "type": "offer",
            "session_id": self.session_id,
            "ice_ufrag": self.ice_ufrag,
            "ice_pwd": self.ice_pwd,
            "fingerprint": self.fingerprint,
            "media": [],
        }
        if audio:
            offer["media"].append({
                "type": "audio", "codecs": self.audio_codecs,
                "direction": "sendrecv"})
        if video:
            offer["media"].append({
                "type": "video", "codecs": self.video_codecs,
                "direction": "sendrecv"})
        if self.candidates:
            offer["candidates"] = [c.to_dict() for c in self.candidates]
        return offer

    def create_answer(self, offer: Dict,
                      candidates: Optional[List[ICECandidate]] = None) -> Dict:
        if candidates:
            self.candidates = candidates
        answer = {
            "type": "answer",
            "session_id": offer["session_id"],
            "ice_ufrag": self.ice_ufrag,
            "ice_pwd": self.ice_pwd,
            "fingerprint": self.fingerprint,
            "media": [],
        }
        for m in offer.get("media", []):
            negotiated_codecs = [c for c in m["codecs"]
                                 if c in (self.audio_codecs if m["type"] == "audio"
                                          else self.video_codecs)]
            if negotiated_codecs:
                answer["media"].append({
                    "type": m["type"],
                    "codecs": negotiated_codecs,
                    "direction": "sendrecv"})
        if self.candidates:
            answer["candidates"] = [c.to_dict() for c in self.candidates]
        return answer

    @staticmethod
    def validate(sdp: Dict) -> bool:
        return (isinstance(sdp, dict)
                and "type" in sdp
                and "session_id" in sdp
                and sdp["type"] in ("offer", "answer"))


class DTLSTransport:
    """DTLS-SRTP encrypted media transport.

    Derives shared secret by sorting both keys before hashing,
    ensuring both sides compute the same secret regardless of order.
    """
    def __init__(self):
        self._local_key: bytes = os.urandom(32)
        self._remote_key: Optional[bytes] = None
        self._shared_secret: Optional[bytes] = None
        self._send_seq = 0
        self._recv_seq = 0
        self.is_established = False
        self.fingerprint = hashlib.sha256(self._local_key).hexdigest()[:32]

    def handshake(self, remote_key: bytes) -> bytes:
        """DTLS handshake — derive shared secret (order-independent)."""
        self._remote_key = remote_key
        # Sort keys so both sides produce identical combined bytes
        combined = b"".join(sorted([self._local_key, remote_key]))
        self._shared_secret = hashlib.sha256(combined).digest()
        self.is_established = True
        log.info("DTLS handshake complete")
        return self._local_key

    def protect(self, media_data: bytes) -> bytes:
        """Encrypt media frame (SRTP-like)."""
        if not self._shared_secret:
            raise RuntimeError("DTLS not established")
        self._send_seq += 1
        header = struct.pack(">I", self._send_seq)
        key_material = hashlib.sha256(
            self._shared_secret + header).digest()
        encrypted = bytes(b ^ key_material[i % 32]
                          for i, b in enumerate(media_data))
        tag = hashlib.sha256(header + encrypted + self._shared_secret).digest()[:16]
        return header + encrypted + tag

    def unprotect(self, srtp_data: bytes) -> Optional[bytes]:
        """Decrypt media frame."""
        if not self._shared_secret or len(srtp_data) < 20:
            return None
        header = srtp_data[:4]
        encrypted = srtp_data[4:-16]
        tag = srtp_data[-16:]
        expected_tag = hashlib.sha256(
            header + encrypted + self._shared_secret).digest()[:16]
        if tag != expected_tag:
            log.warning("SRTP authentication failed!")
            return None
        key_material = hashlib.sha256(
            self._shared_secret + header).digest()
        decrypted = bytes(b ^ key_material[i % 32]
                          for i, b in enumerate(encrypted))
        self._recv_seq += 1
        return decrypted

    @property
    def stats(self) -> Dict:
        return {
            "established": self.is_established,
            "sent": self._send_seq,
            "received": self._recv_seq,
        }


class CallState(Enum):
    IDLE = "idle"
    OFFERING = "offering"
    RINGING = "ringing"
    CONNECTING = "connecting"
    ACTIVE = "active"
    HELD = "held"
    ENDED = "ended"


class WebRTCEngine:
    """WebRTC-style P2P call engine for BridNet."""
    def __init__(self, local_peer_id: str):
        self.local_peer_id = local_peer_id
        self.call_state = CallState.IDLE
        self.ice = ICEAgent(is_controlling=True)
        self.dtls = DTLSTransport()
        self.sdp = SDPSession()
        self._remote_peer_id: Optional[str] = None
        self._call_start: float = 0
        self._on_state_change: Optional[Callable] = None
        self._media_callback: Optional[Callable] = None

    def create_offer(self, remote_peer_id: str,
                     audio: bool = True, video: bool = False) -> Dict:
        self._remote_peer_id = remote_peer_id
        self.ice = ICEAgent(is_controlling=True)
        candidates = self.ice.gather_candidates()
        self.sdp.fingerprint = self.dtls.fingerprint
        offer = self.sdp.create_offer(audio=audio, video=video,
                                       candidates=candidates)
        self._set_state(CallState.OFFERING)
        log.info(f"Call offer → {remote_peer_id} "
                 f"(audio={audio}, video={video}, "
                 f"{len(candidates)} candidates)")
        return offer

    def handle_offer(self, offer: Dict, remote_peer_id: str) -> Dict:
        self._remote_peer_id = remote_peer_id
        self.ice = ICEAgent(is_controlling=False)
        candidates = self.ice.gather_candidates()
        remote_cands = [ICECandidate.from_dict(c)
                        for c in offer.get("candidates", [])]
        self.ice.add_remote_candidates(remote_cands)
        self.sdp.fingerprint = self.dtls.fingerprint
        answer = self.sdp.create_answer(offer, candidates=candidates)
        self._set_state(CallState.RINGING)
        return answer

    def handle_answer(self, answer: Dict):
        remote_cands = [ICECandidate.from_dict(c)
                        for c in answer.get("candidates", [])]
        self.ice.add_remote_candidates(remote_cands)
        self._set_state(CallState.CONNECTING)
        pair = self.ice.run_checks()
        if pair:
            self._set_state(CallState.ACTIVE)
            self._call_start = time.time()
            log.info(f"Call active with {self._remote_peer_id}")
        else:
            self._set_state(CallState.ENDED)
            log.warning("ICE failed — call ended")

    def accept(self):
        self._set_state(CallState.CONNECTING)
        pair = self.ice.run_checks()
        if pair:
            self._set_state(CallState.ACTIVE)
            self._call_start = time.time()

    def send_media(self, data: bytes) -> Optional[bytes]:
        if self.call_state != CallState.ACTIVE:
            return None
        if self.dtls.is_established:
            return self.dtls.protect(data)
        return data

    def receive_media(self, data: bytes) -> Optional[bytes]:
        if self.dtls.is_established:
            return self.dtls.unprotect(data)
        return data

    def hangup(self):
        duration = time.time() - self._call_start if self._call_start else 0
        self._set_state(CallState.ENDED)
        self.ice.close()
        log.info(f"Call ended ({duration:.1f}s)")

    def _set_state(self, state: CallState):
        old = self.call_state
        self.call_state = state
        if self._on_state_change and old != state:
            self._on_state_change(old, state)

    @property
    def call_duration(self) -> float:
        if self._call_start and self.call_state == CallState.ACTIVE:
            return time.time() - self._call_start
        return 0.0

    @property
    def remote_peer(self) -> Optional[str]:
        return self._remote_peer_id

    @property
    def stats(self) -> Dict:
        return {
            "state": self.call_state.value,
            "remote": self._remote_peer_id,
            "duration": round(self.call_duration, 1),
            "ice": self.ice.stats,
            "dtls": self.dtls.stats,
        }
