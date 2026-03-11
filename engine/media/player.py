"""BOSS 27: MEDIA PLAYER — Audio/Video player + Waveform + Voice Messages.

Supports play/pause/seek, waveform generation for voice message bubbles,
inline video player with fullscreen toggle.
"""
import struct, time, math, logging, threading
from typing import Optional, Callable, Dict, List, Tuple
from dataclasses import dataclass
from enum import Enum
log = logging.getLogger("media.player")


class PlaybackState(Enum):
    IDLE = "idle"
    PLAYING = "playing"
    PAUSED = "paused"
    STOPPED = "stopped"
    BUFFERING = "buffering"
    ERROR = "error"


@dataclass
class MediaInfo:
    """Metadata for a media file."""
    duration: float = 0.0         # seconds
    sample_rate: int = 48000
    channels: int = 1
    bitrate: int = 0              # bps
    codec: str = ""
    width: int = 0                # video only
    height: int = 0               # video only
    fps: float = 0.0              # video only
    size_bytes: int = 0
    title: str = ""
    artist: str = ""

    @property
    def is_video(self) -> bool:
        return self.width > 0 and self.height > 0

    @property
    def duration_str(self) -> str:
        m, s = divmod(int(self.duration), 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"


class WaveformGenerator:
    """Generate waveform data for voice message bubbles in chat UI."""

    @staticmethod
    def from_pcm(pcm_data: bytes, num_bars: int = 64,
                 sample_rate: int = 48000) -> List[float]:
        """Generate normalized waveform bars from PCM data.
        Returns list of 0.0-1.0 values for UI rendering.
        """
        if len(pcm_data) < 2:
            return [0.0] * num_bars

        samples = struct.unpack(f"<{len(pcm_data)//2}h", pcm_data)
        total = len(samples)
        chunk_size = max(1, total // num_bars)

        bars = []
        for i in range(num_bars):
            start = i * chunk_size
            end = min(start + chunk_size, total)
            if start >= total:
                bars.append(0.0)
                continue
            chunk = samples[start:end]
            rms = math.sqrt(sum(s * s for s in chunk) / len(chunk)) / 32768.0
            bars.append(min(1.0, rms * 3.0))  # Amplify for visibility

        # Normalize to 0.0–1.0
        peak = max(bars) if bars else 1.0
        if peak > 0:
            bars = [b / peak for b in bars]

        return bars

    @staticmethod
    def from_file_simulation(duration: float, num_bars: int = 64) -> List[float]:
        """Simulate a waveform for preview (before decode)."""
        import random
        random.seed(int(duration * 1000))
        bars = []
        for i in range(num_bars):
            # Natural-looking speech pattern
            envelope = math.sin(math.pi * i / num_bars) * 0.5 + 0.5
            noise = random.random() * 0.6 + 0.2
            bars.append(min(1.0, envelope * noise))
        return bars

    @staticmethod
    def to_svg(bars: List[float], width: int = 200, height: int = 40,
               color: str = "#7c4dff") -> str:
        """Render waveform as SVG string for UI."""
        if not bars:
            return ""
        bar_w = width / len(bars) * 0.7
        gap = width / len(bars) * 0.3
        rects = []
        for i, h_ratio in enumerate(bars):
            bh = max(2, int(h_ratio * height))
            x = i * (bar_w + gap)
            y = (height - bh) // 2
            rects.append(f'<rect x="{x:.1f}" y="{y}" width="{bar_w:.1f}" '
                         f'height="{bh}" rx="1" fill="{color}"/>')
        return (f'<svg width="{width}" height="{height}" '
                f'xmlns="http://www.w3.org/2000/svg">{"".join(rects)}</svg>')


class AudioPlayer:
    """Audio player with play/pause/seek for voice messages & audio files."""
    def __init__(self):
        self.state = PlaybackState.IDLE
        self.info: Optional[MediaInfo] = None
        self._position: float = 0.0    # seconds
        self._volume: float = 1.0      # 0.0–1.0
        self._speed: float = 1.0       # 0.5x–2.0x
        self._pcm_data: Optional[bytes] = None
        self._waveform: Optional[List[float]] = None
        self._on_progress: Optional[Callable] = None
        self._on_complete: Optional[Callable] = None
        self._lock = threading.Lock()

    def load(self, pcm_data: bytes, info: Optional[MediaInfo] = None) -> MediaInfo:
        """Load audio data for playback."""
        with self._lock:
            self._pcm_data = pcm_data
            if info:
                self.info = info
            else:
                sample_rate = 48000
                duration = len(pcm_data) / (sample_rate * 2)  # 16-bit mono
                self.info = MediaInfo(duration=duration, sample_rate=sample_rate,
                                      channels=1, size_bytes=len(pcm_data))
            self._waveform = WaveformGenerator.from_pcm(pcm_data)
            self.state = PlaybackState.STOPPED
            self._position = 0.0
        log.info(f"Loaded audio: {self.info.duration_str}, {len(pcm_data):,}B")
        return self.info

    def play(self, on_progress: Optional[Callable] = None,
             on_complete: Optional[Callable] = None):
        if not self._pcm_data:
            return
        self._on_progress = on_progress
        self._on_complete = on_complete
        self.state = PlaybackState.PLAYING
        log.info(f"▶ Play from {self._position:.1f}s")

    def pause(self):
        if self.state == PlaybackState.PLAYING:
            self.state = PlaybackState.PAUSED
            log.info(f"⏸ Paused at {self._position:.1f}s")

    def stop(self):
        self.state = PlaybackState.STOPPED
        self._position = 0.0
        log.info("⏹ Stopped")

    def seek(self, position: float):
        """Seek to position in seconds."""
        if self.info:
            self._position = max(0, min(position, self.info.duration))
            log.info(f"⏩ Seek to {self._position:.1f}s")

    def advance(self, delta_seconds: float):
        """Called by game loop to advance playback position."""
        if self.state != PlaybackState.PLAYING:
            return
        self._position += delta_seconds * self._speed
        if self._on_progress:
            self._on_progress(self._position, self.progress)
        if self.info and self._position >= self.info.duration:
            self.state = PlaybackState.STOPPED
            self._position = self.info.duration
            if self._on_complete:
                self._on_complete()

    @property
    def position(self) -> float:
        return self._position

    @property
    def progress(self) -> float:
        if not self.info or self.info.duration == 0:
            return 0.0
        return min(1.0, self._position / self.info.duration)

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, v: float):
        self._volume = max(0.0, min(1.0, v))

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, s: float):
        self._speed = max(0.5, min(3.0, s))

    @property
    def waveform(self) -> Optional[List[float]]:
        return self._waveform

    @property
    def stats(self) -> Dict:
        return {
            "state": self.state.value,
            "position": round(self._position, 2),
            "progress": round(self.progress, 4),
            "volume": self._volume,
            "speed": self._speed,
            "duration": self.info.duration_str if self.info else "0:00",
        }


class VideoPlayer:
    """Video player: inline + fullscreen, frame-by-frame."""
    def __init__(self):
        self.state = PlaybackState.IDLE
        self.info: Optional[MediaInfo] = None
        self._position: float = 0.0
        self._volume: float = 1.0
        self._speed: float = 1.0
        self._fullscreen: bool = False
        self._frames: List = []
        self._current_frame_idx: int = 0
        self._on_frame: Optional[Callable] = None
        self._lock = threading.Lock()

    def load(self, frames: List, info: MediaInfo) -> MediaInfo:
        with self._lock:
            self._frames = frames
            self.info = info
            self.state = PlaybackState.STOPPED
            self._position = 0.0
            self._current_frame_idx = 0
        log.info(f"Loaded video: {info.width}x{info.height}, "
                 f"{info.duration_str}, {len(frames)} frames")
        return self.info

    def play(self, on_frame: Optional[Callable] = None):
        self._on_frame = on_frame
        self.state = PlaybackState.PLAYING

    def pause(self):
        if self.state == PlaybackState.PLAYING:
            self.state = PlaybackState.PAUSED

    def stop(self):
        self.state = PlaybackState.STOPPED
        self._position = 0.0
        self._current_frame_idx = 0

    def seek(self, position: float):
        if self.info:
            self._position = max(0, min(position, self.info.duration))
            if self.info.fps > 0:
                self._current_frame_idx = int(self._position * self.info.fps)

    def toggle_fullscreen(self) -> bool:
        self._fullscreen = not self._fullscreen
        log.info(f"Fullscreen: {self._fullscreen}")
        return self._fullscreen

    def advance(self, delta_seconds: float):
        if self.state != PlaybackState.PLAYING:
            return
        self._position += delta_seconds * self._speed
        if self.info and self.info.fps > 0:
            self._current_frame_idx = min(
                int(self._position * self.info.fps), len(self._frames) - 1)
        if self._on_frame and self._current_frame_idx < len(self._frames):
            self._on_frame(self._frames[self._current_frame_idx])
        if self.info and self._position >= self.info.duration:
            self.state = PlaybackState.STOPPED

    @property
    def is_fullscreen(self) -> bool:
        return self._fullscreen

    @property
    def position(self) -> float:
        return self._position

    @property
    def progress(self) -> float:
        if not self.info or self.info.duration == 0:
            return 0.0
        return min(1.0, self._position / self.info.duration)

    @property
    def current_frame_index(self) -> int:
        return self._current_frame_idx

    @property
    def stats(self) -> Dict:
        return {
            "state": self.state.value,
            "position": round(self._position, 2),
            "progress": round(self.progress, 4),
            "frame": self._current_frame_idx,
            "total_frames": len(self._frames),
            "fullscreen": self._fullscreen,
            "speed": self._speed,
        }


class MediaPlayer:
    """Unified media player — auto-selects audio or video."""
    def __init__(self):
        self.audio = AudioPlayer()
        self.video = VideoPlayer()
        self._active: Optional[str] = None  # "audio" or "video"

    def load_audio(self, pcm_data: bytes, info: Optional[MediaInfo] = None) -> MediaInfo:
        self._active = "audio"
        return self.audio.load(pcm_data, info)

    def load_video(self, frames: List, info: MediaInfo) -> MediaInfo:
        self._active = "video"
        return self.video.load(frames, info)

    def play(self, **kw):
        if self._active == "audio":
            self.audio.play(**kw)
        elif self._active == "video":
            self.video.play(**kw)

    def pause(self):
        if self._active == "audio":
            self.audio.pause()
        elif self._active == "video":
            self.video.pause()

    def stop(self):
        if self._active == "audio":
            self.audio.stop()
        elif self._active == "video":
            self.video.stop()

    def seek(self, position: float):
        if self._active == "audio":
            self.audio.seek(position)
        elif self._active == "video":
            self.video.seek(position)

    def advance(self, delta: float):
        if self._active == "audio":
            self.audio.advance(delta)
        elif self._active == "video":
            self.video.advance(delta)

    @property
    def state(self) -> PlaybackState:
        if self._active == "audio":
            return self.audio.state
        if self._active == "video":
            return self.video.state
        return PlaybackState.IDLE

    @property
    def progress(self) -> float:
        if self._active == "audio":
            return self.audio.progress
        if self._active == "video":
            return self.video.progress
        return 0.0

    @property
    def active_type(self) -> Optional[str]:
        return self._active

    @property
    def stats(self) -> Dict:
        if self._active == "audio":
            return {"type": "audio", **self.audio.stats}
        if self._active == "video":
            return {"type": "video", **self.video.stats}
        return {"type": None, "state": "idle"}
