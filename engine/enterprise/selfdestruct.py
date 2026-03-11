"""
BridEngine Feature #98 — Self-Destruct Server
Nuke all data on command. For organizations under threat.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class DestructState(Enum):
    ARMED = "armed"
    TRIGGERED = "triggered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

@dataclass
class DestructConfig:
    config_id: str
    org_id: str
    auth_codes: List[str] = field(default_factory=list)
    min_codes: int = 2  # multi-sig: need N codes to trigger
    countdown_seconds: int = 30
    state: DestructState = DestructState.ARMED
    triggered_at: float = 0.0
    completed_at: float = 0.0
    data_stores: List[str] = field(default_factory=list)
    codes_entered: List[str] = field(default_factory=list)

class SelfDestructManager:
    def __init__(self):
        self._configs: Dict[str, DestructConfig] = {}
        self._wiped_data: Dict[str, Dict] = {}
        self._data_stores: Dict[str, Dict] = {}
        self._counter = 0
        self._logs: List[Dict] = []

    @property
    def config_count(self) -> int:
        return len(self._configs)

    def setup(self, org_id: str, auth_codes: List[str], min_codes: int = 2,
              countdown: int = 30) -> DestructConfig:
        self._counter += 1
        cid = hashlib.sha256(f"destruct:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        cfg = DestructConfig(config_id=cid, org_id=org_id, auth_codes=auth_codes,
                             min_codes=min_codes, countdown_seconds=countdown)
        self._configs[cid] = cfg
        return cfg

    def add_data_store(self, config_id: str, store_name: str, data: Dict = None) -> bool:
        cfg = self._configs.get(config_id)
        if not cfg:
            return False
        cfg.data_stores.append(store_name)
        self._data_stores[f"{config_id}:{store_name}"] = data or {"records": 100}
        return True

    def enter_code(self, config_id: str, code: str) -> bool:
        cfg = self._configs.get(config_id)
        if not cfg or cfg.state != DestructState.ARMED:
            return False
        if code not in cfg.auth_codes or code in cfg.codes_entered:
            return False
        cfg.codes_entered.append(code)
        if len(cfg.codes_entered) >= cfg.min_codes:
            cfg.state = DestructState.TRIGGERED
            cfg.triggered_at = time.time()
        return True

    def is_triggered(self, config_id: str) -> bool:
        cfg = self._configs.get(config_id)
        return cfg.state == DestructState.TRIGGERED if cfg else False

    def execute_wipe(self, config_id: str) -> bool:
        cfg = self._configs.get(config_id)
        if not cfg or cfg.state != DestructState.TRIGGERED:
            return False
        wiped = {}
        for store in cfg.data_stores:
            key = f"{config_id}:{store}"
            wiped[store] = self._data_stores.pop(key, {})
        self._wiped_data[config_id] = wiped
        cfg.state = DestructState.COMPLETED
        cfg.completed_at = time.time()
        self._logs.append({"config": config_id, "action": "wipe", "ts": time.time(),
                           "stores": len(wiped)})
        return True

    def cancel(self, config_id: str) -> bool:
        cfg = self._configs.get(config_id)
        if cfg and cfg.state in (DestructState.ARMED, DestructState.TRIGGERED):
            cfg.state = DestructState.CANCELLED
            cfg.codes_entered.clear()
            return True
        return False

    def get_config(self, config_id: str) -> Optional[DestructConfig]:
        return self._configs.get(config_id)

    def get_wipe_log(self) -> List[Dict]:
        return list(self._logs)

    def verify_wiped(self, config_id: str) -> bool:
        cfg = self._configs.get(config_id)
        if not cfg or cfg.state != DestructState.COMPLETED:
            return False
        for store in cfg.data_stores:
            if f"{config_id}:{store}" in self._data_stores:
                return False
        return True

    def stats(self) -> dict:
        wiped = sum(1 for c in self._configs.values() if c.state == DestructState.COMPLETED)
        return {'configs': self.config_count, 'wiped': wiped,
                'stores': len(self._data_stores)}
