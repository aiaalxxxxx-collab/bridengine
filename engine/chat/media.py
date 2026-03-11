"""engine/chat/media.py - Media processing: image, video, gif, view-once, voice transcript"""
from __future__ import annotations
import hashlib, io, os, time, struct
from dataclasses import dataclass, field
from typing import Optional

# -- Boss 13: Image Compressor --
class ImageCompressor:
    MAX_DIM = 2048
    QUALITY = 85
    THUMB_SIZE = (200, 200)

    @staticmethod
    def compress(data: bytes, *, quality: int = 85, max_dim: int = 2048) -> bytes:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        w, h = img.size
        if max(w, h) > max_dim:
            ratio = max_dim / max(w, h)
            img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality)
        return buf.getvalue()

    @staticmethod
    def thumbnail(data: bytes, size: tuple[int,int] = (200, 200)) -> bytes:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        img.thumbnail(size, Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=70)
        return buf.getvalue()

    @staticmethod
    def get_dimensions(data: bytes) -> tuple[int, int]:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        return img.size


# -- Boss 14: Video Thumbnail --
class VideoThumbnailer:
    @staticmethod
    def extract_frame(path: str, time_sec: float = 0.0) -> Optional[bytes]:
        try:
            import cv2
            cap = cv2.VideoCapture(path)
            if time_sec > 0:
                cap.set(cv2.CAP_PROP_POS_MSEC, time_sec * 1000)
            ok, frame = cap.read()
            cap.release()
            if not ok:
                return None
            _, buf = cv2.imencode('.jpg', frame)
            return buf.tobytes()
        except ImportError:
            return VideoThumbnailer._ffmpeg_fallback(path, time_sec)

    @staticmethod
    def _ffmpeg_fallback(path: str, time_sec: float = 0.0) -> Optional[bytes]:
        import subprocess, tempfile
        out = os.path.join(tempfile.gettempdir(), 'bridnet_vthumb.jpg')
        try:
            subprocess.run([
                'ffmpeg', '-y', '-ss', str(time_sec), '-i', path,
                '-vframes', '1', '-q:v', '2', out
            ], capture_output=True, timeout=10)
            if os.path.exists(out):
                with open(out, 'rb') as f:
                    return f.read()
        except Exception:
            pass
        return None

    @staticmethod
    def get_duration(path: str) -> float:
        try:
            import cv2
            cap = cv2.VideoCapture(path)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            cap.release()
            return frames / fps if fps > 0 else 0.0
        except ImportError:
            return 0.0


# -- Boss 16: GIF Serpent --
T_GIF = 91

@dataclass
class GifResult:
    id: str
    url: str
    preview_url: str
    width: int = 0
    height: int = 0

class GifSearch:
    TENOR_BASE = 'https://tenor.googleapis.com/v2/search'
    GIPHY_BASE = 'https://api.giphy.com/v1/gifs/search'

    def __init__(self, provider: str = 'tenor', api_key: str = ''):
        self.provider = provider
        self.api_key = api_key

    def search(self, query: str, limit: int = 20) -> list[GifResult]:
        if self.provider == 'tenor':
            return self._search_tenor(query, limit)
        return self._search_giphy(query, limit)

    def _search_tenor(self, query: str, limit: int) -> list[GifResult]:
        import urllib.request, json
        url = f'{self.TENOR_BASE}?q={query}&key={self.api_key}&limit={limit}'
        try:
            resp = urllib.request.urlopen(url, timeout=5)
            data = json.loads(resp.read())
            results = []
            for r in data.get('results', []):
                media = r.get('media_formats', {})
                gif = media.get('gif', {})
                tiny = media.get('tinygif', {})
                results.append(GifResult(
                    id=r['id'], url=gif.get('url', ''),
                    preview_url=tiny.get('url', ''),
                    width=gif.get('dims', [0, 0])[0],
                    height=gif.get('dims', [0, 0])[1],
                ))
            return results
        except Exception:
            return []

    def _search_giphy(self, query: str, limit: int) -> list[GifResult]:
        import urllib.request, json
        url = f'{self.GIPHY_BASE}?q={query}&api_key={self.api_key}&limit={limit}'
        try:
            resp = urllib.request.urlopen(url, timeout=5)
            data = json.loads(resp.read())
            results = []
            for r in data.get('data', []):
                orig = r.get('images', {}).get('original', {})
                preview = r.get('images', {}).get('preview_gif', {})
                results.append(GifResult(
                    id=r['id'], url=orig.get('url', ''),
                    preview_url=preview.get('url', ''),
                    width=int(orig.get('width', 0)),
                    height=int(orig.get('height', 0)),
                ))
            return results
        except Exception:
            return []

    @staticmethod
    def build_gif_message(gif: GifResult) -> dict:
        return {'type': T_GIF, 'gif_id': gif.id, 'url': gif.url,
                'preview': gif.preview_url, 'w': gif.width, 'h': gif.height}


# -- Boss 18: View Once Wraith --
T_VIEWONCE = 93

@dataclass
class ViewOnceMessage:
    mid: bytes
    peer: bytes
    media_data: bytes
    media_type: str = 'image'
    created_at: float = field(default_factory=time.time)
    viewed: bool = False
    viewed_at: Optional[float] = None

class ViewOnceManager:
    def __init__(self):
        self._store: dict[bytes, ViewOnceMessage] = {}

    def create(self, peer: bytes, media_data: bytes, media_type: str = 'image') -> ViewOnceMessage:
        mid = hashlib.sha256(media_data + struct.pack('!d', time.time())).digest()[:16]
        msg = ViewOnceMessage(mid=mid, peer=peer, media_data=media_data, media_type=media_type)
        self._store[mid] = msg
        return msg

    def view(self, mid: bytes) -> Optional[bytes]:
        msg = self._store.get(mid)
        if not msg or msg.viewed:
            return None
        msg.viewed = True
        msg.viewed_at = time.time()
        data = msg.media_data
        msg.media_data = b''
        return data

    def is_viewed(self, mid: bytes) -> bool:
        msg = self._store.get(mid)
        return msg.viewed if msg else True

    def cleanup_viewed(self):
        to_del = [mid for mid, m in self._store.items() if m.viewed]
        for mid in to_del:
            del self._store[mid]

    def can_forward(self, mid: bytes) -> bool:
        return False


# -- Boss 19: Voice Transcript --
class VoiceTranscriber:
    def __init__(self, model_size: str = 'base'):
        self.model_size = model_size
        self._model = None

    def _load_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_size, compute_type='int8')

    def transcribe(self, audio_path: str) -> str:
        try:
            self._load_model()
            segments, _ = self._model.transcribe(audio_path)
            return ' '.join(s.text.strip() for s in segments)
        except Exception:
            return self._fallback_transcribe(audio_path)

    def transcribe_with_timestamps(self, audio_path: str) -> list[dict]:
        try:
            self._load_model()
            segments, _ = self._model.transcribe(audio_path)
            return [{'start': s.start, 'end': s.end, 'text': s.text.strip()} for s in segments]
        except Exception:
            return []

    @staticmethod
    def _fallback_transcribe(audio_path: str) -> str:
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.AudioFile(audio_path) as src:
                audio = r.record(src)
            return r.recognize_google(audio)
        except Exception:
            return ''
