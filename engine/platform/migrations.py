"""
BridEngine Feature #59 — Data Migration System
Version upgrades. Schema migrations. Rollback support.
"""
import time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Tuple
from enum import Enum

class MigrationState(Enum):
    PENDING = "pending"
    APPLIED = "applied"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"

@dataclass
class Migration:
    version: str
    name: str
    up_fn: Callable
    down_fn: Optional[Callable] = None
    state: MigrationState = MigrationState.PENDING
    applied_at: float = 0.0
    error: str = ""

class MigrationManager:
    def __init__(self):
        self._migrations: List[Migration] = []
        self._current_version = "0.0.0"
        self._history: List[Tuple[str, str, float]] = []

    @property
    def current_version(self) -> str:
        return self._current_version

    @property
    def migration_count(self) -> int:
        return len(self._migrations)

    @property
    def pending_count(self) -> int:
        return sum(1 for m in self._migrations if m.state == MigrationState.PENDING)

    @property
    def applied_count(self) -> int:
        return sum(1 for m in self._migrations if m.state == MigrationState.APPLIED)

    def add(self, version: str, name: str, up_fn: Callable, down_fn: Callable = None):
        m = Migration(version=version, name=name, up_fn=up_fn, down_fn=down_fn)
        self._migrations.append(m)
        self._migrations.sort(key=lambda x: x.version)

    def migrate(self) -> int:
        applied = 0
        for m in self._migrations:
            if m.state != MigrationState.PENDING:
                continue
            try:
                m.up_fn()
                m.state = MigrationState.APPLIED
                m.applied_at = time.time()
                self._current_version = m.version
                self._history.append(("up", m.version, time.time()))
                applied += 1
            except Exception as e:
                m.state = MigrationState.FAILED
                m.error = str(e)
                break
        return applied

    def migrate_to(self, version: str) -> int:
        applied = 0
        for m in self._migrations:
            if m.version > version:
                break
            if m.state != MigrationState.PENDING:
                continue
            try:
                m.up_fn()
                m.state = MigrationState.APPLIED
                m.applied_at = time.time()
                self._current_version = m.version
                applied += 1
            except Exception as e:
                m.state = MigrationState.FAILED
                m.error = str(e)
                break
        return applied

    def rollback(self, count: int = 1) -> int:
        rolled = 0
        applied = [m for m in reversed(self._migrations) if m.state == MigrationState.APPLIED]
        for m in applied[:count]:
            if m.down_fn:
                try:
                    m.down_fn()
                    m.state = MigrationState.ROLLED_BACK
                    self._history.append(("down", m.version, time.time()))
                    rolled += 1
                except Exception as e:
                    m.error = str(e)
                    break
            else:
                break
        remaining = [m for m in self._migrations if m.state == MigrationState.APPLIED]
        self._current_version = remaining[-1].version if remaining else "0.0.0"
        return rolled

    def get_migration(self, version: str) -> Optional[Migration]:
        for m in self._migrations:
            if m.version == version:
                return m
        return None

    def list_pending(self) -> List[Migration]:
        return [m for m in self._migrations if m.state == MigrationState.PENDING]

    def list_applied(self) -> List[Migration]:
        return [m for m in self._migrations if m.state == MigrationState.APPLIED]

    def get_history(self) -> List[Tuple[str, str, float]]:
        return list(self._history)

    def reset(self):
        for m in self._migrations:
            m.state = MigrationState.PENDING
            m.applied_at = 0
        self._current_version = "0.0.0"

    def stats(self) -> dict:
        return {
            'version': self._current_version,
            'total': self.migration_count,
            'applied': self.applied_count,
            'pending': self.pending_count,
        }
