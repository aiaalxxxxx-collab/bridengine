"""BridEngine Chat Selection — multi-select messages."""
from typing import List, Set


class MessageSelection:
    def __init__(self):
        self._selected: Set[bytes] = set()

    def toggle(self, mid: bytes):
        if mid in self._selected:
            self._selected.discard(mid)
        else:
            self._selected.add(mid)

    def select(self, mid: bytes):
        self._selected.add(mid)

    def deselect(self, mid: bytes):
        self._selected.discard(mid)

    def clear(self):
        self._selected.clear()

    def is_selected(self, mid: bytes) -> bool:
        return mid in self._selected

    @property
    def selected(self) -> List[bytes]:
        return list(self._selected)

    @property
    def count(self) -> int:
        return len(self._selected)

    def get_texts(self, db) -> str:
        texts = []
        for mid in self._selected:
            row = db.conn.execute(
                "SELECT payload FROM messages WHERE id=?", (mid,)
            ).fetchone()
            if row:
                texts.append(row[0].decode("utf-8", errors="replace"))
        return "\n".join(texts)

    @property
    def empty(self) -> bool:
        return len(self._selected) == 0
