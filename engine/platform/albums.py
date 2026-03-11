"""
BridEngine Feature #85 — Shared Albums
Collaborative photo albums in groups.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class Photo:
    photo_id: str
    uploader: str
    filename: str
    size_kb: int = 0
    caption: str = ""
    likes: set = field(default_factory=set)
    uploaded: float = field(default_factory=time.time)

@dataclass
class Album:
    album_id: str
    name: str
    group_id: str
    creator: str
    photos: List[Photo] = field(default_factory=list)
    contributors: set = field(default_factory=set)
    created: float = field(default_factory=time.time)

class AlbumManager:
    def __init__(self):
        self._albums: Dict[str, Album] = {}
        self._counter = 0

    @property
    def album_count(self) -> int:
        return len(self._albums)

    def create(self, name: str, group_id: str, creator: str) -> Album:
        self._counter += 1
        aid = hashlib.sha256(f"album:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        album = Album(album_id=aid, name=name, group_id=group_id, creator=creator)
        album.contributors.add(creator)
        self._albums[aid] = album
        return album

    def add_photo(self, album_id: str, uploader: str, filename: str,
                  size_kb: int = 0, caption: str = "") -> Optional[Photo]:
        a = self._albums.get(album_id)
        if not a:
            return None
        self._counter += 1
        pid = hashlib.sha256(f"photo:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        photo = Photo(photo_id=pid, uploader=uploader, filename=filename,
                      size_kb=size_kb, caption=caption)
        a.photos.append(photo)
        a.contributors.add(uploader)
        return photo

    def remove_photo(self, album_id: str, photo_id: str) -> bool:
        a = self._albums.get(album_id)
        if not a:
            return False
        for i, p in enumerate(a.photos):
            if p.photo_id == photo_id:
                a.photos.pop(i)
                return True
        return False

    def like_photo(self, album_id: str, photo_id: str, user_id: str) -> bool:
        a = self._albums.get(album_id)
        if not a:
            return False
        for p in a.photos:
            if p.photo_id == photo_id:
                p.likes.add(user_id)
                return True
        return False

    def get_album(self, album_id: str) -> Optional[Album]:
        return self._albums.get(album_id)

    def get_group_albums(self, group_id: str) -> List[Album]:
        return [a for a in self._albums.values() if a.group_id == group_id]

    def photo_count(self, album_id: str) -> int:
        a = self._albums.get(album_id)
        return len(a.photos) if a else 0

    def delete(self, album_id: str) -> bool:
        if album_id in self._albums:
            del self._albums[album_id]
            return True
        return False

    def stats(self) -> dict:
        total_photos = sum(len(a.photos) for a in self._albums.values())
        return {'albums': self.album_count, 'photos': total_photos}
