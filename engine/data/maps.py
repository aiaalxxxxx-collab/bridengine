"""
BridEngine Feature #26 — Offline Maps
Cached OpenStreetMap tiles for mesh zones. No internet needed.
"""
import os, hashlib, time, math, struct
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

@dataclass
class MapTile:
    x: int
    y: int
    zoom: int
    data: bytes
    cached: float = field(default_factory=time.time)

    @property
    def key(self) -> str:
        return f"{self.zoom}/{self.x}/{self.y}"

    @property
    def size(self) -> int:
        return len(self.data)

@dataclass
class GeoRect:
    min_lat: float
    min_lon: float
    max_lat: float
    max_lon: float

    def contains(self, lat: float, lon: float) -> bool:
        return self.min_lat <= lat <= self.max_lat and self.min_lon <= lon <= self.max_lon

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.min_lat + self.max_lat) / 2, (self.min_lon + self.max_lon) / 2)

class OfflineMaps:
    def __init__(self, cache_dir: str = "map_cache"):
        self._cache_dir = cache_dir
        self._tiles: Dict[str, MapTile] = {}
        self._regions: Dict[str, GeoRect] = {}
        self._total_size = 0
        self._max_cache = 100 * 1024 * 1024  # 100MB

    @property
    def tile_count(self) -> int:
        return len(self._tiles)

    @property
    def cache_size(self) -> int:
        return self._total_size

    @property
    def region_count(self) -> int:
        return len(self._regions)

    @staticmethod
    def lat_lon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
        n = 2 ** zoom
        x = int((lon + 180.0) / 360.0 * n)
        lat_rad = math.radians(lat)
        y = int((1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n)
        return x, y

    @staticmethod
    def tile_to_lat_lon(x: int, y: int, zoom: int) -> Tuple[float, float]:
        n = 2 ** zoom
        lon = x / n * 360.0 - 180.0
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
        return lat, lon

    def store_tile(self, tile: MapTile) -> bool:
        if self._total_size + tile.size > self._max_cache:
            self._evict(tile.size)
        self._tiles[tile.key] = tile
        self._total_size += tile.size
        return True

    def get_tile(self, zoom: int, x: int, y: int) -> Optional[MapTile]:
        key = f"{zoom}/{x}/{y}"
        return self._tiles.get(key)

    def get_tiles_for_area(self, rect: GeoRect, zoom: int) -> List[MapTile]:
        x1, y1 = self.lat_lon_to_tile(rect.max_lat, rect.min_lon, zoom)
        x2, y2 = self.lat_lon_to_tile(rect.min_lat, rect.max_lon, zoom)
        tiles = []
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                t = self.get_tile(zoom, x, y)
                if t:
                    tiles.append(t)
        return tiles

    def define_region(self, name: str, rect: GeoRect):
        self._regions[name] = rect

    def get_region(self, name: str) -> Optional[GeoRect]:
        return self._regions.get(name)

    def tiles_needed(self, rect: GeoRect, zoom: int) -> int:
        x1, y1 = self.lat_lon_to_tile(rect.max_lat, rect.min_lon, zoom)
        x2, y2 = self.lat_lon_to_tile(rect.min_lat, rect.max_lon, zoom)
        return (x2 - x1 + 1) * (y2 - y1 + 1)

    def has_coverage(self, lat: float, lon: float, zoom: int) -> bool:
        x, y = self.lat_lon_to_tile(lat, lon, zoom)
        return f"{zoom}/{x}/{y}" in self._tiles

    def _evict(self, needed: int):
        tiles = sorted(self._tiles.values(), key=lambda t: t.cached)
        freed = 0
        while freed < needed and tiles:
            old = tiles.pop(0)
            del self._tiles[old.key]
            freed += old.size
            self._total_size -= old.size

    def clear_cache(self):
        self._tiles.clear()
        self._total_size = 0

    def stats(self) -> dict:
        return {
            'tiles': self.tile_count,
            'size_mb': round(self._total_size / 1024 / 1024, 2),
            'regions': list(self._regions.keys()),
        }
