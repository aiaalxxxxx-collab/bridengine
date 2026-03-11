"""
BridEngine Feature #55 — Configuration System
Hierarchical config. Environment overrides. Type-safe.
"""
import os, json, copy
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

class ConfigManager:
    def __init__(self, defaults: Dict[str, Any] = None):
        self._defaults = defaults or {}
        self._values: Dict[str, Any] = {}
        self._overrides: Dict[str, Any] = {}
        self._env_prefix = "BRID_"
        self._validators: Dict[str, callable] = {}
        self._listeners: Dict[str, List[callable]] = {}
        self._frozen = False

    @property
    def is_frozen(self) -> bool:
        return self._frozen

    def freeze(self):
        self._frozen = True

    def unfreeze(self):
        self._frozen = False

    def set(self, key: str, value: Any) -> bool:
        if self._frozen:
            return False
        if key in self._validators:
            if not self._validators[key](value):
                return False
        old = self.get(key)
        self._values[key] = value
        if key in self._listeners:
            for cb in self._listeners[key]:
                cb(key, old, value)
        return True

    def get(self, key: str, default: Any = None) -> Any:
        env_key = self._env_prefix + key.upper().replace(".", "_")
        env_val = os.environ.get(env_key)
        if env_val is not None:
            return env_val
        if key in self._overrides:
            return self._overrides[key]
        if key in self._values:
            return self._values[key]
        if key in self._defaults:
            return self._defaults[key]
        return default

    def get_int(self, key: str, default: int = 0) -> int:
        val = self.get(key, default)
        try:
            return int(val)
        except (TypeError, ValueError):
            return default

    def get_bool(self, key: str, default: bool = False) -> bool:
        val = self.get(key, default)
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.lower() in ("true", "1", "yes")
        return bool(val)

    def get_float(self, key: str, default: float = 0.0) -> float:
        val = self.get(key, default)
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def override(self, key: str, value: Any):
        self._overrides[key] = value

    def remove_override(self, key: str):
        self._overrides.pop(key, None)

    def add_validator(self, key: str, fn: callable):
        self._validators[key] = fn

    def on_change(self, key: str, fn: callable):
        if key not in self._listeners:
            self._listeners[key] = []
        self._listeners[key].append(fn)

    def delete(self, key: str) -> bool:
        if self._frozen:
            return False
        return self._values.pop(key, None) is not None

    def keys(self) -> List[str]:
        all_keys = set(self._defaults.keys()) | set(self._values.keys()) | set(self._overrides.keys())
        return sorted(all_keys)

    def to_dict(self) -> Dict[str, Any]:
        result = dict(self._defaults)
        result.update(self._values)
        result.update(self._overrides)
        return result

    def export_json(self) -> str:
        return json.dumps(self._values, default=str, indent=2)

    def import_json(self, data: str) -> bool:
        if self._frozen:
            return False
        try:
            self._values = json.loads(data)
            return True
        except json.JSONDecodeError:
            return False

    @property
    def count(self) -> int:
        return len(self.keys())
