""""File Transfer — drag-drop, chunked, progress, resume, view-once."""
import os, hashlib, time

CHUNK_SIZE = 256 * 1024  # 256KB


class FileTransfer:
    def __init__(self):
        self.transfers = {}  # transfer_id -> state

    def start_send(self, filepath):
        fid = os.urandom(8)
        size = os.path.getsize(filepath)
        chunks = (size + CHUNK_SIZE - 1) // CHUNK_SIZE
        self.transfers[fid] = {
            "path": filepath, "size": size, "chunks": chunks,
            "sent": 0, "hash": hashlib.sha256(), "ts": time.time(),
        }
        return fid

    def get_chunk(self, fid, index):
        state = self.transfers[fid]
        with open(state["path"], "rb") as f:
            f.seek(index * CHUNK_SIZE)
            data = f.read(CHUNK_SIZE)
        state["hash"].update(data)
        state["sent"] = index + 1
        return data

    def progress(self, fid):
        s = self.transfers.get(fid)
        if not s: return 0.0
        return s["sent"] / max(s["chunks"], 1)

    def resume(self, fid, from_chunk):
        s = self.transfers.get(fid)
        if s:
            s["sent"] = from_chunk


class ViewOnce:
    TTL = 5  # seconds after open

    def __init__(self):
        self._opened = {}

    def open(self, msg_id):
        self._opened[msg_id] = time.time()

    def is_expired(self, msg_id):
        t = self._opened.get(msg_id)
        if t is None: return False
        return time.time() - t > self.TTL

    def cleanup(self, db):
        now = time.time()
        for mid, t in list(self._opened.items()):
            if now - t > self.TTL:
                db.conn.execute("DELETE FROM messages WHERE id=?", (mid,))
                del self._opened[mid]
        db.conn.commit()
