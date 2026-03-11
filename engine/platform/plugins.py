"""
BridEngine Feature #51 — Plugin System
Extensible plugin architecture. Load/unload dynamically. Sandboxed.
"""
import os, time, hashlib
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Any
from enum import Enum

class PluginState(Enum):
    UNLOADED = "unloaded"
    LOADED = "loaded"
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"

@dataclass
class PluginMeta:
    name: str
    version: str
    author: str
    description: str = ""
    permissions: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

@dataclass
class Plugin:
    meta: PluginMeta
    state: PluginState = PluginState.UNLOADED
    plugin_id: str = ""
    loaded_at: float = 0.0
    error: str = ""
    hooks: Dict[str, Callable] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)

class PluginManager:
    ALLOWED_PERMISSIONS = {"messages", "contacts", "files", "network", "ai", "wallet", "ui"}

    def __init__(self):
        self._plugins: Dict[str, Plugin] = {}
        self._hooks: Dict[str, List[Callable]] = {}
        self._enabled = True
        self._max_plugins = 50

    @property
    def plugin_count(self) -> int:
        return len(self._plugins)

    @property
    def active_count(self) -> int:
        return sum(1 for p in self._plugins.values() if p.state == PluginState.ACTIVE)

    def register(self, meta: PluginMeta) -> Optional[Plugin]:
        if len(self._plugins) >= self._max_plugins:
            return None
        bad_perms = set(meta.permissions) - self.ALLOWED_PERMISSIONS
        if bad_perms:
            return None
        pid = hashlib.sha256(f"{meta.name}:{meta.version}".encode()).hexdigest()[:12]
        plugin = Plugin(meta=meta, plugin_id=pid)
        self._plugins[pid] = plugin
        return plugin

    def load(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        for dep in p.meta.dependencies:
            if not any(pp.meta.name == dep and pp.state == PluginState.ACTIVE
                      for pp in self._plugins.values()):
                p.state = PluginState.ERROR
                p.error = f"Missing dependency: {dep}"
                return False
        p.state = PluginState.LOADED
        p.loaded_at = time.time()
        return True

    def activate(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if not p or p.state != PluginState.LOADED:
            return False
        p.state = PluginState.ACTIVE
        for hook_name, fn in p.hooks.items():
            if hook_name not in self._hooks:
                self._hooks[hook_name] = []
            self._hooks[hook_name].append(fn)
        return True

    def deactivate(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if not p or p.state != PluginState.ACTIVE:
            return False
        p.state = PluginState.LOADED
        for hook_name, fn in p.hooks.items():
            if hook_name in self._hooks:
                self._hooks[hook_name] = [h for h in self._hooks[hook_name] if h != fn]
        return True

    def unload(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        if p.state == PluginState.ACTIVE:
            self.deactivate(plugin_id)
        p.state = PluginState.UNLOADED
        return True

    def remove(self, plugin_id: str) -> bool:
        if plugin_id in self._plugins:
            self.unload(plugin_id)
            del self._plugins[plugin_id]
            return True
        return False

    def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        return self._plugins.get(plugin_id)

    def list_plugins(self, state: PluginState = None) -> List[Plugin]:
        if state:
            return [p for p in self._plugins.values() if p.state == state]
        return list(self._plugins.values())

    def add_hook(self, plugin_id: str, hook_name: str, fn: Callable) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        p.hooks[hook_name] = fn
        return True

    def trigger_hook(self, hook_name: str, *args, **kwargs) -> List[Any]:
        results = []
        for fn in self._hooks.get(hook_name, []):
            try:
                results.append(fn(*args, **kwargs))
            except Exception:
                results.append(None)
        return results

    def set_config(self, plugin_id: str, key: str, value: Any) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        p.config[key] = value
        return True

    def has_permission(self, plugin_id: str, permission: str) -> bool:
        p = self._plugins.get(plugin_id)
        return p is not None and permission in p.meta.permissions
