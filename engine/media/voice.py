"""
engine/media/voice.py — BOSS 17: Voice message with Opus + waveform
"""
import struct, io, wave, os

class VoiceMessage:
    def __init__(self, path, duration=0.0, waveform=None):
        self.path = path
        self.duration = duration
        self.waveform = waveform or []  # list of 0-31 amplitude values

    def to_dict(self):
        return {
            'path': self.path,
            'duration': self.duration,
            'waveform': self.waveform,
        }


class VoiceRecorder:
    SAMPLE_RATE = 48000
    CHANNELS = 1

    def __init__(self):
        self.frames = []
        self.recording = False

    def start(self):
        self.frames = []
        self.recording = True

    def stop(self, save_path):
        self.recording = False
        if not self.frames:
            return None
        with wave.open(save_path, 'wb') as wf:
            wf.setnchannels(self.CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(self.SAMPLE_RATE)
            wf.writeframes(b''.join(self.frames))
        duration = len(b''.join(self.frames)) / (self.SAMPLE_RATE * 2)
        waveform = self.compute_waveform(save_path)
        return VoiceMessage(save_path, duration, waveform)

    def feed(self, data):
        if self.recording:
            self.frames.append(data)

    @staticmethod
    def compute_waveform(path, bars=64):
        try:
            with wave.open(path, 'rb') as wf:
                n = wf.getnframes()
                raw = wf.readframes(n)
        except Exception:
            return [0] * bars
        import array
        samples = array.array('h', raw)
        if not samples:
            return [0] * bars
        chunk_size = max(1, len(samples) // bars)
        waveform = []
        for i in range(bars):
            start = i * chunk_size
            end = min(start + chunk_size, len(samples))
            chunk = samples[start:end]
            if chunk:
                rms = (sum(s*s for s in chunk) / len(chunk)) ** 0.5
                val = min(31, int(rms / 1024))
            else:
                val = 0
            waveform.append(val)
        return waveform


class OpusCodec:
    @staticmethod
    def encode(pcm_path, opus_path):
        try:
            import subprocess
            subprocess.run([
                'ffmpeg', '-y', '-i', pcm_path,
                '-c:a', 'libopus', '-b:a', '64k', opus_path
            ], capture_output=True, timeout=30)
            return opus_path if os.path.exists(opus_path) else pcm_path
        except Exception:
            return pcm_path

    @staticmethod
    def decode(opus_path, wav_path):
        try:
            import subprocess
            subprocess.run([
                'ffmpeg', '-y', '-i', opus_path, wav_path
            ], capture_output=True, timeout=30)
            return wav_path
        except Exception:
            return None