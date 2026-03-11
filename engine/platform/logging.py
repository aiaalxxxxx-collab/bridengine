"""
BridEngine Feature #57 — Structured Logging
JSON logs. Log levels. Rotation. Searchable.
"""
import time, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import IntEnum

class LogLevel(IntEnum):
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50

@dataclass
class LogEntry:
    level: LogLevel
    message: str
    module: str = ""
    timestamp: float = field(default_factory=time.time)
    data: Dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps({
            'level': self.level.name, 'message': self.message,
            'module': self.module, 'ts': self.timestamp, 'data': self.data
        }, default=str)

class Logger:
    def __init__(self, module: str = ""):
        self._module = module
        self._entries: List[LogEntry] = []
        self._level = LogLevel.DEBUG
        self._max_entries = 5000
        self._handlers: List[Callable] = []
        self._muted_modules: set = set()

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    @property
    def level(self) -> LogLevel:
        return self._level

    def set_level(self, level: LogLevel):
        self._level = level

    def add_handler(self, fn: Callable):
        self._handlers.append(fn)

    def mute_module(self, module: str):
        self._muted_modules.add(module)

    def unmute_module(self, module: str):
        self._muted_modules.discard(module)

    def _log(self, level: LogLevel, message: str, module: str = "", **data):
        if level < self._level:
            return
        mod = module or self._module
        if mod in self._muted_modules:
            return
        entry = LogEntry(level=level, message=message, module=mod, data=data)
        self._entries.append(entry)
        if len(self._entries) > self._max_entries:
            self._entries = self._entries[-self._max_entries//2:]
        for handler in self._handlers:
            handler(entry)

    def debug(self, msg: str, **data): self._log(LogLevel.DEBUG, msg, **data)
    def info(self, msg: str, **data): self._log(LogLevel.INFO, msg, **data)
    def warning(self, msg: str, **data): self._log(LogLevel.WARNING, msg, **data)
    def error(self, msg: str, **data): self._log(LogLevel.ERROR, msg, **data)
    def critical(self, msg: str, **data): self._log(LogLevel.CRITICAL, msg, **data)

    def search(self, query: str, level: LogLevel = None) -> List[LogEntry]:
        results = []
        q = query.lower()
        for e in self._entries:
            if level and e.level != level:
                continue
            if q in e.message.lower() or q in e.module.lower():
                results.append(e)
        return results

    def get_entries(self, level: LogLevel = None, module: str = None,
                    limit: int = 100) -> List[LogEntry]:
        entries = self._entries
        if level:
            entries = [e for e in entries if e.level >= level]
        if module:
            entries = [e for e in entries if e.module == module]
        return entries[-limit:]

    def clear(self):
        self._entries.clear()

    def export_json(self, limit: int = 100) -> str:
        entries = self._entries[-limit:]
        return json.dumps([json.loads(e.to_json()) for e in entries], indent=2)

    def error_count(self) -> int:
        return sum(1 for e in self._entries if e.level >= LogLevel.ERROR)

    def stats(self) -> dict:
        levels = {}
        for e in self._entries:
            levels[e.level.name] = levels.get(e.level.name, 0) + 1
        return {'total': self.entry_count, 'levels': levels, 'errors': self.error_count()}
