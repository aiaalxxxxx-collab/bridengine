"""Boss 41: MINI APP RUNTIME."""
import time, json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Callable
from enum import Enum

class MiniAppError(Exception): pass

class ViewportSize(Enum):
    COMPACT = 50
    HALF = 80
    FULL = 100

@dataclass
class MiniAppPermission:
    name: str
    granted: bool = False
    description: str = ""

@dataclass
class MiniAppInfo:
    app_id: str
    title: str
    url: str
    bot_id: int = 0
    version: str = "1.0"
    permissions: List[str] = field(default_factory=list)

class BridAppSDK:
    """JS SDK bridge: window.BridNet.*"""
    def __init__(self, app: MiniAppInfo, user_id: int = 0):
        self.app = app
        self.user_id = user_id
        self._data_sent: List[str] = []
        self._alerts: List[str] = []
        self._payments: List[dict] = []
        self._viewport = ViewportSize.COMPACT
        self._theme = "dark"
        self._closed = False
        self._local_storage: Dict[str, str] = {}

    def getUserInfo(self) -> dict:
        return {"id": self.user_id, "theme": self._theme}

    def sendData(self, data: str):
        self._data_sent.append(data)

    def showAlert(self, msg: str):
        self._alerts.append(msg)

    def showConfirm(self, msg: str) -> bool:
        self._alerts.append(f"CONFIRM:{msg}")
        return True

    def hapticFeedback(self):
        pass

    def requestPayment(self, amount: float, to: str = "", description: str = "") -> dict:
        p = {"amount": amount, "to": to, "description": description, "status": "pending"}
        self._payments.append(p)
        return p

    def close(self):
        self._closed = True

    def expand(self):
        self._viewport = ViewportSize.FULL

    def collapse(self):
        self._viewport = ViewportSize.COMPACT

    @property
    def is_closed(self) -> bool:
        return self._closed

    @property
    def viewport(self) -> ViewportSize:
        return self._viewport

    def setItem(self, key: str, value: str):
        self._local_storage[key] = value

    def getItem(self, key: str) -> Optional[str]:
        return self._local_storage.get(key)

    @property
    def storage_count(self) -> int:
        return len(self._local_storage)

class MiniAppSandbox:
    """Isolated execution environment."""
    def __init__(self, app: MiniAppInfo, user_id: int = 0):
        self.app = app
        self.sdk = BridAppSDK(app, user_id)
        self._running = False
        self._permissions: Dict[str, MiniAppPermission] = {}
        for p in app.permissions:
            self._permissions[p] = MiniAppPermission(name=p)

    def start(self):
        self._running = True

    def stop(self):
        self._running = False
        self.sdk.close()

    @property
    def is_running(self) -> bool:
        return self._running

    def grant_permission(self, name: str) -> bool:
        if name in self._permissions:
            self._permissions[name].granted = True
            return True
        return False

    def has_permission(self, name: str) -> bool:
        p = self._permissions.get(name)
        return p.granted if p else False

    @property
    def granted_permissions(self) -> List[str]:
        return [n for n, p in self._permissions.items() if p.granted]
