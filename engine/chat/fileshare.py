"""
engine/chat/fileshare.py — BOSS 12-14: Chunked file transfer with resume
+ image compression + video thumbnail
"""
import os, struct, hashlib, io

CHUNK_SIZE = 64 * 1024  # 64KB
MAX_RELAY = 100 * 1024 * 1024   # 100MB via relay
MAX_DIRECT = 4 * 1024**3        # 4GB via mesh direct

class FileChunk:
    __slots__ = ('file_id','seq','total','data','offset')
    def __init__(self, file_id, seq, total, data, offset=0):
        self.file_id = file_id
        self.seq = seq
        self.total = total
        self.data = data
        self.offset = offset

    def to_bytes(self):
        hdr = struct.pack('!16sIII', self.file_id, self.seq, self.total, len(self.data))
        return hdr + self.data

    @classmethod
    def from_bytes(cls, raw):
        fid, seq, total, dlen = struct.unpack('!16sIII', raw[:28])
        return cls(fid, seq, total, raw[28:28+dlen])


class FileSender:
    def __init__(self, path, net=None, peer=None):
        self.path = path
        self.net = net
        self.peer = peer
        self.file_id = hashlib.md5(path.encode() + os.urandom(8)).digest()
        self.size = os.path.getsize(path)
        self.total = (self.size + CHUNK_SIZE - 1) // CHUNK_SIZE
        self.sent = 0

    def send_all(self, start_seq=0):
        with open(self.path, 'rb') as f:
            f.seek(start_seq * CHUNK_SIZE)
            for seq in range(start_seq, self.total):
                data = f.read(CHUNK_SIZE)
                chunk = FileChunk(self.file_id, seq, self.total, data)
                if self.net and self.peer:
                    self.net.send_raw(self.peer, chunk.to_bytes())
                self.sent = seq + 1
                yield chunk

    @property
    def progress(self):
        return self.sent / max(self.total, 1)


class FileReceiver:
    def __init__(self, file_id, total, save_path):
        self.file_id = file_id
        self.total = total
        self.save_path = save_path
        self.received = {}
        self.done = False

    def accept(self, chunk):
        self.received[chunk.seq] = chunk.data
        if len(self.received) == self.total:
            self._assemble()

    def _assemble(self):
        with open(self.save_path, 'wb') as f:
            for i in range(self.total):
                f.write(self.received[i])
        self.received.clear()
        self.done = True

    @property
    def progress(self):
        return len(self.received) / max(self.total, 1)

    @property
    def missing(self):
        return [i for i in range(self.total) if i not in self.received]


# BOSS 13: Image compression
class ImageCompressor:
    QUALITY = 85
    MAX_DIM = 2048

    @staticmethod
    def compress(input_path, output_path=None):
        try:
            from PIL import Image
        except ImportError:
            return input_path
        img = Image.open(input_path)
        if max(img.size) > ImageCompressor.MAX_DIM:
            img.thumbnail((ImageCompressor.MAX_DIM, ImageCompressor.MAX_DIM), Image.LANCZOS)
        out = output_path or input_path.rsplit('.', 1)[0] + '_compressed.jpg'
        img.save(out, 'JPEG', quality=ImageCompressor.QUALITY, optimize=True)
        return out

    @staticmethod
    def thumbnail(input_path, size=(128, 128)):
        try:
            from PIL import Image
            img = Image.open(input_path)
            img.thumbnail(size, Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, 'JPEG', quality=60)
            return buf.getvalue()
        except ImportError:
            return b''


# BOSS 14: Video thumbnail
class VideoThumbnailer:
    @staticmethod
    def extract(video_path, output_path=None):
        out = output_path or video_path.rsplit('.', 1)[0] + '_thumb.jpg'
        try:
            import cv2
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            cap.release()
            if ret:
                cv2.imwrite(out, frame)
                return out
        except ImportError:
            pass
        # fallback ffmpeg
        import subprocess
        try:
            subprocess.run([
                'ffmpeg', '-y', '-i', video_path,
                '-ss', '0', '-vframes', '1', '-f', 'image2', out
            ], capture_output=True, timeout=10)
            if os.path.exists(out):
                return out
        except Exception:
            pass
        return None