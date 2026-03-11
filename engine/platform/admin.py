"""
BridEngine Feature #90 — Admin Dashboard (was #91 in MD)
Web admin panel for companies. User/group management.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class AdminRole(Enum):
    SUPER = "super"
    MODERATOR = "moderator"
    VIEWER = "viewer"

class ActionType(Enum):
    BAN = "ban"
    UNBAN = "unban"
    MUTE = "mute"
    DELETE = "delete"
    WARN = "warn"

@dataclass
class AdminAction:
    action_id: str
    admin: str
    target: str
    action: ActionType
    reason: str = ""
    timestamp: float = field(default_factory=time.time)

@dataclass
class AdminUser:
    user_id: str
    role: AdminRole
    added: float = field(default_factory=time.time)

class AdminDashboard:
    def __init__(self):
        self._admins: Dict[str, AdminUser] = {}
        self._actions: List[AdminAction] = []
        self._banned: set = set()
        self._muted: set = set()
        self._warnings: Dict[str, int] = {}
        self._counter = 0
        self._system_stats: Dict[str, int] = {"users": 0, "messages": 0, "groups": 0}

    @property
    def admin_count(self) -> int:
        return len(self._admins)

    def add_admin(self, user_id: str, role: AdminRole = AdminRole.MODERATOR) -> AdminUser:
        admin = AdminUser(user_id=user_id, role=role)
        self._admins[user_id] = admin
        return admin

    def remove_admin(self, user_id: str) -> bool:
        if user_id in self._admins:
            del self._admins[user_id]
            return True
        return False

    def is_admin(self, user_id: str) -> bool:
        return user_id in self._admins

    def ban(self, admin: str, target: str, reason: str = "") -> bool:
        if not self.is_admin(admin) or target in self._banned:
            return False
        self._banned.add(target)
        self._log_action(admin, target, ActionType.BAN, reason)
        return True

    def unban(self, admin: str, target: str) -> bool:
        if not self.is_admin(admin) or target not in self._banned:
            return False
        self._banned.discard(target)
        self._log_action(admin, target, ActionType.UNBAN)
        return True

    def mute(self, admin: str, target: str, reason: str = "") -> bool:
        if not self.is_admin(admin):
            return False
        self._muted.add(target)
        self._log_action(admin, target, ActionType.MUTE, reason)
        return True

    def warn(self, admin: str, target: str, reason: str = "") -> int:
        if not self.is_admin(admin):
            return 0
        self._warnings[target] = self._warnings.get(target, 0) + 1
        self._log_action(admin, target, ActionType.WARN, reason)
        return self._warnings[target]

    def is_banned(self, user_id: str) -> bool:
        return user_id in self._banned

    def is_muted(self, user_id: str) -> bool:
        return user_id in self._muted

    def get_warnings(self, user_id: str) -> int:
        return self._warnings.get(user_id, 0)

    def _log_action(self, admin: str, target: str, action: ActionType, reason: str = ""):
        self._counter += 1
        aid = hashlib.sha256(f"act:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        self._actions.append(AdminAction(aid, admin, target, action, reason))

    def get_actions(self, limit: int = 50) -> List[AdminAction]:
        return self._actions[-limit:]

    def get_actions_by_admin(self, admin: str) -> List[AdminAction]:
        return [a for a in self._actions if a.admin == admin]

    def set_system_stat(self, key: str, value: int):
        self._system_stats[key] = value

    def get_system_stats(self) -> Dict[str, int]:
        return dict(self._system_stats)

    def stats(self) -> dict:
        return {
            'admins': self.admin_count, 'actions': len(self._actions),
            'banned': len(self._banned), 'muted': len(self._muted),
        }
