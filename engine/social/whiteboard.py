"""
BridEngine Feature #74 — Collaborative Whiteboard
Real-time shared drawing canvas. Multi-user. Layers. Undo/redo.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple
from enum import Enum

class ToolType(Enum):
    PEN = "pen"
    ERASER = "eraser"
    TEXT = "text"
    SHAPE = "shape"
    LINE = "line"

@dataclass
class Stroke:
    stroke_id: str
    user: str
    tool: ToolType
    points: List[Tuple[float, float]]
    color: str = "#000000"
    width: float = 2.0
    layer: int = 0
    timestamp: float = field(default_factory=time.time)

@dataclass
class Whiteboard:
    board_id: str
    name: str
    owner: str
    strokes: List[Stroke] = field(default_factory=list)
    users: set = field(default_factory=set)
    layers: int = 1
    width: int = 1920
    height: int = 1080
    created: float = field(default_factory=time.time)

class WhiteboardManager:
    def __init__(self):
        self._boards: Dict[str, Whiteboard] = {}
        self._undo_stack: Dict[str, List[Stroke]] = {}
        self._counter = 0

    @property
    def board_count(self) -> int:
        return len(self._boards)

    def create(self, name: str, owner: str) -> Whiteboard:
        self._counter += 1
        bid = hashlib.sha256(f"wb:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        board = Whiteboard(board_id=bid, name=name, owner=owner)
        board.users.add(owner)
        self._boards[bid] = board
        self._undo_stack[bid] = []
        return board

    def join(self, board_id: str, user: str) -> bool:
        b = self._boards.get(board_id)
        if b:
            b.users.add(user)
            return True
        return False

    def draw(self, board_id: str, user: str, tool: ToolType,
             points: List[Tuple[float, float]], color: str = "#000000",
             width: float = 2.0, layer: int = 0) -> Optional[Stroke]:
        b = self._boards.get(board_id)
        if not b or user not in b.users:
            return None
        self._counter += 1
        sid = hashlib.sha256(f"s:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:8]
        stroke = Stroke(stroke_id=sid, user=user, tool=tool, points=points,
                        color=color, width=width, layer=layer)
        b.strokes.append(stroke)
        return stroke

    def undo(self, board_id: str, user: str) -> bool:
        b = self._boards.get(board_id)
        if not b or not b.strokes:
            return False
        for i in range(len(b.strokes)-1, -1, -1):
            if b.strokes[i].user == user:
                stroke = b.strokes.pop(i)
                self._undo_stack[board_id].append(stroke)
                return True
        return False

    def redo(self, board_id: str, user: str) -> bool:
        stack = self._undo_stack.get(board_id, [])
        for i in range(len(stack)-1, -1, -1):
            if stack[i].user == user:
                stroke = stack.pop(i)
                b = self._boards[board_id]
                b.strokes.append(stroke)
                return True
        return False

    def clear(self, board_id: str) -> bool:
        b = self._boards.get(board_id)
        if b:
            b.strokes.clear()
            return True
        return False

    def add_layer(self, board_id: str) -> int:
        b = self._boards.get(board_id)
        if b:
            b.layers += 1
            return b.layers
        return 0

    def get_strokes(self, board_id: str, layer: int = None) -> List[Stroke]:
        b = self._boards.get(board_id)
        if not b: return []
        if layer is not None:
            return [s for s in b.strokes if s.layer == layer]
        return list(b.strokes)

    def get_board(self, board_id: str) -> Optional[Whiteboard]:
        return self._boards.get(board_id)

    def stroke_count(self, board_id: str) -> int:
        b = self._boards.get(board_id)
        return len(b.strokes) if b else 0

    def stats(self) -> dict:
        total_strokes = sum(len(b.strokes) for b in self._boards.values())
        return {'boards': self.board_count, 'strokes': total_strokes}
