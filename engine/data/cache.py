"""BOSS 23: CACHE LAYER — LRU + TTL + Disk Cache + Image Cache.

L1 (memory LRU) → L2 (disk HTTP cache) → L3 (image/texture).
Target: 90%+ cache hit ratio on hot data.
"""
import time, hashlib, json, os, logging, threading
from typing import Any, Dict, Optional, Tuple
from pathlib import Path
from collections import OrderedDict
log = logging.getLogger("data.cache")


class LRUCache:
    """Thread-safe LRU memory cache with TTL."""
    def __init__(self, maxsize: int = 1024, default_ttl: float = 300.0):
        self._maxsize = maxsize
        self._default_ttl = default_ttl
        self._data: OrderedDict[str, Tuple[Any, float]] = OrderedDict()
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0

    def get(self, key: str, default=None) -> Any:
        with self._lock:
            if key not in self._data:
                self._misses += 1; return default
            val, exp = self._data[key]
            if exp and time.time() > exp:
                del self._data[key]
                self._misses += 1; return default
            self._data.move_to_end(key)
            self._hits += 1
            return val

    def set(self, key: str, value: Any, ttl: Optional[float] = None):
        t = ttl if ttl is not None else self._default_ttl
        exp = time.time() + t if t > 0 else 0
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
            self._data[key] = (value, exp)
            while len(self._data) > self._maxsize:
                self._data.popitem(last=False)

    def delete(self, key: str):
        with self._lock:
            self._data.pop(key, None)

    def clear(self):
        with self._lock:
            self._data.clear()
            self._hits = self._misses = 0

    def evict_expired(self) -> int:
        now = time.time()
        evicted = 0
        with self._lock:
            expired = [k for k, (_, exp) in self._data.items() if exp and now > exp]
            for k in expired:
                del self._data[k]; evicted += 1
        return evicted

    @property
    def size(self) -> int: return len(self._data)

    @property
    def hit_ratio(self) -> float:
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0

    @property
    def stats(self) -> Dict:
        return {"size": self.size, "maxsize": self._maxsize,
                "hits": self._hits, "misses": self._misses,
                "hit_ratio": round(self.hit_ratio, 4)}

    def __contains__(self, key): return self.get(key) is not None
    def __len__(self): return self.size


class DiskCache:
    """Disk-based cache — BridBrowser HTTP cache, tile cache, etc."""
    def __init__(self, cache_dir: str = ".cache", max_size_mb: int = 256):
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._max_bytes = max_size_mb * 1024 * 1024
        self._index_path = self._dir / "_index.json"
        self._index: Dict[str, Dict] = self._load_index()

    def _load_index(self) -> Dict:
        if self._index_path.exists():
            try:
                return json.loads(self._index_path.read_text())
            except:
                pass
        return {}

    def _save_index(self):
        self._index_path.write_text(json.dumps(self._index))

    def _key_hash(self, key: str) -> str:
        return hashlib.sha256(key.encode()).hexdigest()[:24]

    def get(self, key: str) -> Optional[bytes]:
        h = self._key_hash(key)
        meta = self._index.get(h)
        if not meta:
            return None
        if meta.get("expires") and time.time() > meta["expires"]:
            self.delete(key); return None
        fpath = self._dir / h
        if not fpath.exists():
            del self._index[h]; return None
        meta["last_access"] = time.time()
        self._save_index()
        return fpath.read_bytes()

    def set(self, key: str, data: bytes, ttl: float = 3600,
            headers: Optional[Dict] = None):
        h = self._key_hash(key)
        fpath = self._dir / h
        fpath.write_bytes(data)
        self._index[h] = {
            "key": key, "size": len(data), "created": time.time(),
            "expires": time.time() + ttl if ttl > 0 else 0,
            "last_access": time.time(), "headers": headers or {}
        }
        self._save_index()
        self._evict_if_needed()

    def delete(self, key: str):
        h = self._key_hash(key)
        fpath = self._dir / h
        if fpath.exists():
            fpath.unlink()
        self._index.pop(h, None)
        self._save_index()

    def _evict_if_needed(self):
        total = sum(m.get("size", 0) for m in self._index.values())
        if total <= self._max_bytes:
            return
        items = sorted(self._index.items(), key=lambda x: x[1].get("last_access", 0))
        while total > self._max_bytes * 0.8 and items:
            h, meta = items.pop(0)
            fpath = self._dir / h
            if fpath.exists():
                fpath.unlink()
            total -= meta.get("size", 0)
            del self._index[h]
        self._save_index()

    def clear(self):
        for h in list(self._index):
            fpath = self._dir / h
            if fpath.exists():
                fpath.unlink()
        self._index.clear()
        self._save_index()

    @property
    def total_size(self) -> int:
        return sum(m.get("size", 0) for m in self._index.values())

    @property
    def entry_count(self) -> int:
        return len(self._index)

    @property
    def stats(self) -> Dict:
        return {"entries": self.entry_count,
                "total_size_mb": round(self.total_size / 1048576, 2),
                "max_size_mb": self._max_bytes // 1048576}


class ImageCache:
    """In-memory image/texture cache with size tracking."""
    def __init__(self, max_mb: int = 128):
        self._cache: Dict[str, Tuple[bytes, int, float]] = {}
        self._max_bytes = max_mb * 1024 * 1024
        self._total = 0
        self._lock = threading.Lock()

    def _hash(self, key: str) -> str:
        return hashlib.md5(key.encode()).hexdigest()

    def get(self, key: str) -> Optional[bytes]:
        h = self._hash(key)
        with self._lock:
            if h not in self._cache:
                return None
            data, sz, _ = self._cache[h]
            self._cache[h] = (data, sz, time.time())
            return data

    def put(self, key: str, data: bytes):
        h = self._hash(key)
        sz = len(data)
        with self._lock:
            if h in self._cache:
                self._total -= self._cache[h][1]
            self._cache[h] = (data, sz, time.time())
            self._total += sz
            self._evict()

    def _evict(self):
        while self._total > self._max_bytes and self._cache:
            oldest = min(self._cache, key=lambda k: self._cache[k][2])
            self._total -= self._cache[oldest][1]
            del self._cache[oldest]

    def clear(self):
        with self._lock:
            self._cache.clear()
            self._total = 0

    @property
    def stats(self) -> Dict:
        return {"entries": len(self._cache),
                "total_mb": round(self._total / 1048576, 2),
                "max_mb": self._max_bytes // 1048576}


class CacheLayer:
    """Unified cache: L1 (memory) → L2 (disk) → L3 (image textures)."""
    def __init__(self, cache_dir: str = ".cache",
                 mem_maxsize: int = 2048, disk_max_mb: int = 256,
                 img_max_mb: int = 128):
        self.l1 = LRUCache(maxsize=mem_maxsize, default_ttl=300)
        self.l2 = DiskCache(cache_dir=cache_dir, max_size_mb=disk_max_mb)
        self.l3 = ImageCache(max_mb=img_max_mb)

    def get(self, key: str) -> Optional[Any]:
        val = self.l1.get(key)
        if val is not None:
            return val
        data = self.l2.get(key)
        if data is not None:
            self.l1.set(key, data)
            return data
        return None

    def set(self, key: str, value, ttl: float = 300, persist: bool = False):
        self.l1.set(key, value, ttl)
        if persist and isinstance(value, bytes):
            self.l2.set(key, value, ttl)

    def invalidate(self, key: str):
        self.l1.delete(key)
        self.l2.delete(key)

    def clear_all(self):
        self.l1.clear()
        self.l2.clear()
        self.l3.clear()

    @property
    def stats(self) -> Dict:
        return {"l1_memory": self.l1.stats,
                "l2_disk": self.l2.stats,
                "l3_image": self.l3.stats}
