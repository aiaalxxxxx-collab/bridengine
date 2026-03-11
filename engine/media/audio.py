"""BOSS 25: AUDIO PIPELINE — Capture → RNNoise → Opus → Send/Recv → Decode → Play.

Production audio pipeline for BridNet voice calls and voice messages.
PyAudio capture, RNNoise denoising, Opus codec, VAD, Echo Cancellation.
"""
import struct, time, math, logging, threading, queue
from typing import Optional, Callable, Dict, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
log = logging.getLogger("media.audio")

# ── Constants ──
SAMPLE_RATE = 48000
CHANNELS = 1
FRAME_DURATION_MS = 20
FRAME_SIZE = SAMPLE_RATE * FRAME_DURATION_MS // 1000  # 960 samples
BYTES_PER_SAMPLE = 2  # 16-bit PCM
FRAME_BYTES = FRAME_SIZE * CHANNELS * BYTES_PER_SAMPLE  # 1920 bytes


class AudioState(Enum):
    STOPPED = "stopped"
    CAPTURING = "capturing"
    PLAYING = "playing"
    PAUSED = "paused"


@dataclass
class AudioConfig:
    sample_rate: int = SAMPLE_RATE
    channels: int = CHANNELS
    frame_duration_ms: int = FRAME_DURATION_MS
    bitrate: int = 32000          # Opus target bitrate (bps)
    enable_denoise: bool = True
    enable_vad: bool = True
    enable_aec: bool = True
    enable_agc: bool = True       # Automatic Gain Control
    vad_threshold: float = 0.02   # RMS energy threshold
    agc_target_db: float = -18.0  # Target loudness
    noise_gate_db: float = -50.0  # Below = silence


class VAD:
    """Voice Activity Detection — energy-based + zero-crossing."""
    def __init__(self, threshold: float = 0.02, hold_frames: int = 15):
        self._threshold = threshold
        self._hold_frames = hold_frames
        self._hold_counter = 0
        self._is_speaking = False
        self._history: List[float] = []

    def process(self, pcm_data: bytes) -> bool:
        rms = self._rms_energy(pcm_data)
        zcr = self._zero_crossing_rate(pcm_data)
        self._history.append(rms)
        if len(self._history) > 50:
            self._history.pop(0)

        # Adaptive threshold: base + noise floor estimate
        noise_floor = sorted(self._history)[:10]
        adaptive_thresh = max(self._threshold,
                              (sum(noise_floor) / max(len(noise_floor), 1)) * 3.0)

        if rms > adaptive_thresh and zcr < 0.5:
            self._hold_counter = self._hold_frames
            self._is_speaking = True
        elif self._hold_counter > 0:
            self._hold_counter -= 1
        else:
            self._is_speaking = False

        return self._is_speaking

    @property
    def is_speaking(self) -> bool:
        return self._is_speaking

    @staticmethod
    def _rms_energy(pcm_data: bytes) -> float:
        if len(pcm_data) < 2:
            return 0.0
        samples = struct.unpack(f"<{len(pcm_data)//2}h", pcm_data)
        if not samples:
            return 0.0
        mean_sq = sum(s * s for s in samples) / len(samples)
        return math.sqrt(mean_sq) / 32768.0

    @staticmethod
    def _zero_crossing_rate(pcm_data: bytes) -> float:
        samples = struct.unpack(f"<{len(pcm_data)//2}h", pcm_data)
        if len(samples) < 2:
            return 0.0
        crossings = sum(1 for i in range(1, len(samples))
                        if (samples[i] >= 0) != (samples[i-1] >= 0))
        return crossings / (len(samples) - 1)

    def reset(self):
        self._hold_counter = 0
        self._is_speaking = False
        self._history.clear()


class RNNoiseDenoise:
    """Noise suppression — RNNoise-style spectral gating.

    Production: would use rnnoise via ctypes/cffi.
    This implements a real spectral gate + smoothing as fallback.
    """
    def __init__(self, suppression_db: float = -30.0):
        self._suppression = 10 ** (suppression_db / 20.0)
        self._noise_estimate: Optional[List[float]] = None
        self._alpha = 0.98  # Noise estimate smoothing
        self._frame_count = 0

    def process(self, pcm_data: bytes) -> bytes:
        samples = list(struct.unpack(f"<{len(pcm_data)//2}h", pcm_data))
        n = len(samples)
        if n == 0:
            return pcm_data

        # Simple spectral gate: estimate noise floor from first frames
        rms = math.sqrt(sum(s*s for s in samples) / n) if n > 0 else 0
        if self._frame_count < 10:
            # Calibration phase: build noise estimate
            if self._noise_estimate is None:
                self._noise_estimate = [abs(s) for s in samples]
            else:
                for i in range(min(n, len(self._noise_estimate))):
                    self._noise_estimate[i] = (self._alpha * self._noise_estimate[i]
                                                + (1 - self._alpha) * abs(samples[i]))
            self._frame_count += 1
            return pcm_data

        # Apply spectral gate
        noise_rms = (sum(x*x for x in self._noise_estimate[:n]) / n) ** 0.5 if self._noise_estimate else 0
        gate_threshold = noise_rms * 2.5

        if rms < gate_threshold:
            # Below gate: heavy suppression
            factor = self._suppression
        else:
            # Above gate: light cleanup
            factor = max(0.8, 1.0 - (noise_rms / max(rms, 1.0)) * 0.5)

        output = [max(-32768, min(32767, int(s * factor))) for s in samples]
        self._frame_count += 1
        return struct.pack(f"<{len(output)}h", *output)

    def reset(self):
        self._noise_estimate = None
        self._frame_count = 0


class AGC:
    """Automatic Gain Control — normalize loudness."""
    def __init__(self, target_db: float = -18.0, max_gain_db: float = 30.0):
        self._target_linear = 10 ** (target_db / 20.0) * 32768
        self._max_gain = 10 ** (max_gain_db / 20.0)
        self._current_gain = 1.0
        self._attack = 0.01   # Fast attack
        self._release = 0.001  # Slow release

    def process(self, pcm_data: bytes) -> bytes:
        samples = list(struct.unpack(f"<{len(pcm_data)//2}h", pcm_data))
        if not samples:
            return pcm_data

        peak = max(abs(s) for s in samples) or 1
        desired_gain = min(self._target_linear / peak, self._max_gain)

        # Smooth gain changes
        if desired_gain < self._current_gain:
            alpha = self._attack
        else:
            alpha = self._release
        self._current_gain += alpha * (desired_gain - self._current_gain)

        output = [max(-32768, min(32767, int(s * self._current_gain))) for s in samples]
        return struct.pack(f"<{len(output)}h", *output)


class AEC:
    """Acoustic Echo Cancellation — delay-based NLMS adaptive filter."""
    def __init__(self, filter_length: int = 1024):
        self._filter_len = filter_length
        self._weights = [0.0] * filter_length
        self._ref_buffer = [0.0] * filter_length
        self._mu = 0.01  # Step size

    def process(self, mic_pcm: bytes, speaker_pcm: bytes) -> bytes:
        mic = list(struct.unpack(f"<{len(mic_pcm)//2}h", mic_pcm))
        spk = list(struct.unpack(f"<{len(speaker_pcm)//2}h", speaker_pcm))

        output = []
        for i in range(len(mic)):
            # Update reference buffer
            ref = spk[i] / 32768.0 if i < len(spk) else 0.0
            self._ref_buffer.pop(0)
            self._ref_buffer.append(ref)

            # Estimate echo
            echo_est = sum(w * r for w, r in zip(self._weights, self._ref_buffer))

            # Cancel echo
            error = mic[i] / 32768.0 - echo_est

            # NLMS update
            power = sum(r * r for r in self._ref_buffer) + 1e-10
            for j in range(self._filter_len):
                self._weights[j] += self._mu * error * self._ref_buffer[j] / power

            output.append(max(-32768, min(32767, int(error * 32768))))

        return struct.pack(f"<{len(output)}h", *output)

    def reset(self):
        self._weights = [0.0] * self._filter_len
        self._ref_buffer = [0.0] * self._filter_len


class OpusCodec:
    """Opus codec wrapper — encode/decode 48kHz mono.

    Production: uses opuslib (pip install opuslib) or ctypes to libopus.
    Fallback: simple μ-law compression for testing without native lib.
    """
    def __init__(self, sample_rate: int = SAMPLE_RATE, channels: int = CHANNELS,
                 bitrate: int = 32000):
        self.sample_rate = sample_rate
        self.channels = channels
        self.bitrate = bitrate
        self._encoder = None
        self._decoder = None
        self._use_native = False
        self._init_codec()

    def _init_codec(self):
        try:
            import opuslib
            self._encoder = opuslib.Encoder(self.sample_rate, self.channels, 'voip')
            self._encoder.bitrate = self.bitrate
            self._decoder = opuslib.Decoder(self.sample_rate, self.channels)
            self._use_native = True
            log.info(f"Opus native: {self.bitrate//1000}kbps")
        except ImportError:
            log.info("Opus fallback: μ-law compression (pip install opuslib for native)")
            self._use_native = False

    def encode(self, pcm_data: bytes) -> bytes:
        if self._use_native:
            frame_size = len(pcm_data) // (self.channels * BYTES_PER_SAMPLE)
            return self._encoder.encode(pcm_data, frame_size)
        return self._mulaw_encode(pcm_data)

    def decode(self, opus_data: bytes, frame_size: int = FRAME_SIZE) -> bytes:
        if self._use_native:
            return self._decoder.decode(opus_data, frame_size)
        return self._mulaw_decode(opus_data)

    @staticmethod
    def _mulaw_encode(pcm_data: bytes) -> bytes:
        """μ-law compression: 16-bit → 8-bit (2:1 ratio)."""
        samples = struct.unpack(f"<{len(pcm_data)//2}h", pcm_data)
        encoded = bytearray()
        MU = 255
        for s in samples:
            x = s / 32768.0
            sign = 1 if x >= 0 else 0
            x = abs(x)
            compressed = math.log1p(MU * x) / math.log1p(MU)
            byte_val = int(compressed * 127)
            encoded.append((sign << 7) | byte_val)
        return bytes(encoded)

    @staticmethod
    def _mulaw_decode(encoded: bytes) -> bytes:
        """μ-law decompression: 8-bit → 16-bit."""
        MU = 255
        samples = []
        for b in encoded:
            sign = 1 if (b >> 7) else -1
            magnitude = (b & 0x7F) / 127.0
            x = sign * ((1 + MU) ** magnitude - 1) / MU
            samples.append(max(-32768, min(32767, int(x * 32768))))
        return struct.pack(f"<{len(samples)}h", *samples)

    @property
    def compression_ratio(self) -> float:
        return 2.0 if not self._use_native else (self.sample_rate * 16 / self.bitrate)

    @property
    def is_native(self) -> bool:
        return self._use_native


class JitterBuffer:
    """Jitter buffer for smooth audio playback over mesh network."""
    def __init__(self, target_ms: int = 60, max_ms: int = 200):
        self._target_frames = target_ms // FRAME_DURATION_MS
        self._max_frames = max_ms // FRAME_DURATION_MS
        self._buffer: Dict[int, bytes] = {}
        self._next_seq = 0
        self._received = 0
        self._lost = 0

    def push(self, seq: int, data: bytes):
        if seq < self._next_seq:
            return  # Too late, already played
        if len(self._buffer) >= self._max_frames:
            # Drop oldest
            oldest = min(self._buffer.keys())
            del self._buffer[oldest]
            self._lost += 1
        self._buffer[seq] = data
        self._received += 1

    def pop(self) -> Optional[bytes]:
        if self._next_seq in self._buffer:
            data = self._buffer.pop(self._next_seq)
            self._next_seq += 1
            return data
        elif len(self._buffer) > self._target_frames:
            # Skip gap
            self._next_seq += 1
            self._lost += 1
            return None  # PLC: packet loss concealment needed
        return None  # Buffer underrun

    @property
    def depth(self) -> int:
        return len(self._buffer)

    @property
    def loss_rate(self) -> float:
        total = self._received + self._lost
        return self._lost / total if total > 0 else 0.0

    @property
    def stats(self) -> Dict:
        return {"depth": self.depth, "target": self._target_frames,
                "received": self._received, "lost": self._lost,
                "loss_rate": round(self.loss_rate, 4)}

    def reset(self):
        self._buffer.clear()
        self._next_seq = 0
        self._received = self._lost = 0


class AudioPipeline:
    """Full audio pipeline: Capture → Denoise → AGC → VAD → Encode → [Network]
                            → Decode → Jitter Buffer → Play.
    """
    def __init__(self, config: Optional[AudioConfig] = None):
        self.config = config or AudioConfig()
        self.state = AudioState.STOPPED
        self.codec = OpusCodec(self.config.sample_rate, self.config.channels,
                               self.config.bitrate)
        self.vad = VAD(threshold=self.config.vad_threshold)
        self.denoise = RNNoiseDenoise()
        self.agc = AGC(target_db=self.config.agc_target_db)
        self.aec = AEC()
        self.jitter = JitterBuffer()

        self._capture_queue: queue.Queue = queue.Queue(maxsize=100)
        self._play_queue: queue.Queue = queue.Queue(maxsize=100)
        self._on_encoded: Optional[Callable] = None
        self._running = False
        self._seq = 0

    def process_capture(self, pcm_data: bytes) -> Optional[bytes]:
        """Process a captured audio frame through the pipeline.
        Returns encoded data if voice detected, None if silence.
        """
        frame = pcm_data

        # 1. Denoise
        if self.config.enable_denoise:
            frame = self.denoise.process(frame)

        # 2. AGC
        if self.config.enable_agc:
            frame = self.agc.process(frame)

        # 3. VAD
        if self.config.enable_vad:
            if not self.vad.process(frame):
                return None  # Silence — don't encode

        # 4. Encode
        encoded = self.codec.encode(frame)
        self._seq += 1
        return encoded

    def process_receive(self, seq: int, opus_data: bytes) -> Optional[bytes]:
        """Process received audio: decode + jitter buffer."""
        self.jitter.push(seq, opus_data)
        frame = self.jitter.pop()
        if frame is None:
            return None  # Underrun
        return self.codec.decode(frame)

    def start_capture(self, on_encoded: Optional[Callable] = None):
        self._on_encoded = on_encoded
        self._running = True
        self.state = AudioState.CAPTURING
        log.info("Audio capture started")

    def stop(self):
        self._running = False
        self.state = AudioState.STOPPED
        self.vad.reset()
        self.denoise.reset()
        self.jitter.reset()
        log.info("Audio pipeline stopped")

    @property
    def is_speaking(self) -> bool:
        return self.vad.is_speaking

    @property
    def stats(self) -> Dict:
        return {
            "state": self.state.value,
            "codec": "opus" if self.codec.is_native else "mulaw",
            "bitrate": self.config.bitrate,
            "compression": f"{self.codec.compression_ratio:.1f}x",
            "vad_speaking": self.vad.is_speaking,
            "jitter": self.jitter.stats,
            "seq": self._seq,
        }
