"""
BridEngine Feature #19 — Air-Gap Bridge
Data transfer via ultrasonic audio between devices with no radio connection.
"""
import os, struct, hashlib, time, math
from dataclasses import dataclass, field
from typing import Optional, List, Tuple
from enum import Enum

class AirGapState(Enum):
    IDLE = "idle"
    SENDING = "sending"
    RECEIVING = "receiving"
    COMPLETE = "complete"
    ERROR = "error"

@dataclass
class AirGapConfig:
    freq_low: int = 18000
    freq_high: int = 19000
    bit_duration_ms: int = 50
    sample_rate: int = 44100
    preamble: bytes = b'\xAA\x55\xAA\x55'
    max_payload: int = 256
    error_correction: bool = True

@dataclass
class AirGapPacket:
    payload: bytes
    checksum: str
    timestamp: float = field(default_factory=time.time)
    size: int = 0

    def __post_init__(self):
        self.size = len(self.payload)

class AirGapBridge:
    def __init__(self, config: Optional[AirGapConfig] = None):
        self._config = config or AirGapConfig()
        self._state = AirGapState.IDLE
        self._tx_queue: List[bytes] = []
        self._rx_buffer = bytearray()
        self._packets_sent = 0
        self._packets_received = 0
        self._bytes_transferred = 0
        self._errors = 0
        self._history: List[AirGapPacket] = []

    @property
    def state(self) -> AirGapState:
        return self._state

    @property
    def config(self) -> AirGapConfig:
        return self._config

    @property
    def packets_sent(self) -> int:
        return self._packets_sent

    @property
    def packets_received(self) -> int:
        return self._packets_received

    @property
    def bytes_transferred(self) -> int:
        return self._bytes_transferred

    @property
    def error_count(self) -> int:
        return self._errors

    def _checksum(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()[:16]

    def _add_ecc(self, data: bytes) -> bytes:
        if self._config.error_correction:
            result = bytearray()
            for b in data:
                result.extend([b, b, b])
            return bytes(result)
        return data

    def _decode_ecc(self, data: bytes) -> bytes:
        if self._config.error_correction:
            result = bytearray()
            for i in range(0, len(data) - 2, 3):
                a, b, c = data[i], data[i+1], data[i+2]
                vote = a if (a == b or a == c) else b
                result.append(vote)
            return bytes(result)
        return data

    def encode_for_send(self, data: bytes) -> Optional[AirGapPacket]:
        if len(data) > self._config.max_payload:
            return None
        self._state = AirGapState.SENDING
        checksum = self._checksum(data)
        header = self._config.preamble + struct.pack('>H', len(data))
        ecc_data = self._add_ecc(data)
        full = header + ecc_data + checksum.encode()[:8]
        pkt = AirGapPacket(payload=data, checksum=checksum)
        self._packets_sent += 1
        self._bytes_transferred += len(data)
        self._history.append(pkt)
        self._tx_queue.append(full)
        return pkt

    def generate_tones(self, data: bytes) -> List[Tuple[int, float]]:
        tones = []
        dur = self._config.bit_duration_ms / 1000.0
        for byte in data:
            for bit in range(7, -1, -1):
                if (byte >> bit) & 1:
                    tones.append((self._config.freq_high, dur))
                else:
                    tones.append((self._config.freq_low, dur))
        return tones

    def receive_data(self, raw: bytes) -> Optional[AirGapPacket]:
        self._state = AirGapState.RECEIVING
        preamble = self._config.preamble
        idx = raw.find(preamble)
        if idx < 0:
            self._state = AirGapState.ERROR
            self._errors += 1
            return None
        after = raw[idx + len(preamble):]
        if len(after) < 2:
            self._errors += 1
            return None
        payload_len = struct.unpack('>H', after[:2])[0]
        ecc_len = payload_len * 3 if self._config.error_correction else payload_len
        body = after[2:2 + ecc_len]
        decoded = self._decode_ecc(body)
        checksum_recv = after[2 + ecc_len:2 + ecc_len + 8]
        expected = self._checksum(decoded)[:8]
        if checksum_recv.decode(errors='ignore') != expected:
            self._state = AirGapState.ERROR
            self._errors += 1
            return None
        self._state = AirGapState.COMPLETE
        pkt = AirGapPacket(payload=decoded, checksum=self._checksum(decoded))
        self._packets_received += 1
        self._bytes_transferred += len(decoded)
        self._history.append(pkt)
        return pkt

    def estimate_transfer_time(self, data_size: int) -> float:
        bits = data_size * 8
        if self._config.error_correction:
            bits *= 3
        bits += len(self._config.preamble) * 8 + 16 + 64
        return bits * (self._config.bit_duration_ms / 1000.0)

    @property
    def bitrate(self) -> float:
        return 1000.0 / self._config.bit_duration_ms

    def get_pending(self) -> List[bytes]:
        return list(self._tx_queue)

    def clear(self):
        self._tx_queue.clear()
        self._rx_buffer.clear()
        self._state = AirGapState.IDLE

    def history(self) -> List[AirGapPacket]:
        return list(self._history)
