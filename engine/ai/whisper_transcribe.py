"""
engine/ai/whisper_transcribe.py — BOSS 19: Voice-to-text via faster-whisper
"""

class VoiceTranscriber:
    def __init__(self, model_size='tiny'):
        self.model_size = model_size
        self._model = None

    def _load(self):
        if self._model:
            return
        try:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_size, compute_type='int8')
        except ImportError:
            self._model = None

    def transcribe(self, audio_path):
        self._load()
        if not self._model:
            return None  # whisper not installed
        try:
            segments, info = self._model.transcribe(audio_path)
            text = ' '.join(s.text.strip() for s in segments)
            return text if text.strip() else None
        except Exception:
            return None

    @property
    def available(self):
        try:
            import faster_whisper
            return True
        except ImportError:
            return False