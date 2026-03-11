""""Whisper Voice-to-Text — local or API transcription."""
import subprocess, os, tempfile


class WhisperSTT:
    MODELS = ["tiny", "base", "small", "medium"]

    def __init__(self, model="tiny"):
        self.model = model
        self._available = None

    def is_available(self):
        if self._available is None:
            try:
                result = subprocess.run(["whisper", "--help"], capture_output=True, timeout=5)
                self._available = result.returncode == 0
            except Exception:
                self._available = False
        return self._available

    def transcribe(self, audio_path, language=None):
        if not self.is_available():
            return self._fallback_transcribe(audio_path)

        cmd = ["whisper", audio_path, "--model", self.model, "--output_format", "txt"]
        if language:
            cmd.extend(["--language", language])

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return result.stdout.strip()
        except Exception as e:
            return f"[Transcription error: {e}]"

    def transcribe_bytes(self, audio_bytes, ext=".opus"):
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            f.write(audio_bytes)
            tmp = f.name
        try:
            return self.transcribe(tmp)
        finally:
            os.unlink(tmp)

    def _fallback_transcribe(self, path):
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.AudioFile(path) as src:
                audio = r.record(src)
            return r.recognize_google(audio)
        except Exception:
            return "[No STT engine available]"
