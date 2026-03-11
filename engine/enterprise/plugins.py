"""
BridEngine Feature #96 — Plugin API
VSCode-style extensions. Register hooks, events, commands.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Any
from enum import Enum

class PluginState(Enum):
    INSTALLED = "installed"
    ACTIVE = "active"
    DISABLED = "disabled"

@dataclass
class Plugin:
    plugin_id: str
    name: str
    version: str
    author: str
    description: str = ""
    state: PluginState = PluginState.INSTALLED
    hooks: Dict[str, Callable] = field(default_factory=dict)
    commands: Dict[str, Callable] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)
    installed_at: float = field(default_factory=time.time)

class PluginManager:
    def __init__(self):
        self._plugins: Dict[str, Plugin] = {}
        self._hooks: Dict[str, List[str]] = {}  # event -> [plugin_ids]
        self._counter = 0

    @property
    def plugin_count(self) -> int:
        return len(self._plugins)

    def install(self, name: str, version: str, author: str,
                description: str = "") -> Plugin:
        self._counter += 1
        pid = hashlib.sha256(f"plugin:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        plugin = Plugin(plugin_id=pid, name=name, version=version,
                        author=author, description=description)
        self._plugins[pid] = plugin
        return plugin

    def activate(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if p and p.state != PluginState.ACTIVE:
            p.state = PluginState.ACTIVE
            return True
        return False

    def deactivate(self, plugin_id: str) -> bool:
        p = self._plugins.get(plugin_id)
        if p and p.state == PluginState.ACTIVE:
            p.state = PluginState.DISABLED
            return True
        return False

    def uninstall(self, plugin_id: str) -> bool:
        if plugin_id in self._plugins:
            for event, pids in self._hooks.items():
                if plugin_id in pids:
                    pids.remove(plugin_id)
            del self._plugins[plugin_id]
            return True
        return False

    def register_hook(self, plugin_id: str, event: str, callback: Callable) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        p.hooks[event] = callback
        if event not in self._hooks:
            self._hooks[event] = []
        self._hooks[event].append(plugin_id)
        return True

    def register_command(self, plugin_id: str, command: str, handler: Callable) -> bool:
        p = self._plugins.get(plugin_id)
        if not p:
            return False
        p.commands[command] = handler
        return True

    def emit(self, event: str, data: Any = None) -> List[Any]:
        results = []
        for pid in self._hooks.get(event, []):
            p = self._plugins.get(pid)
            if p and p.state == PluginState.ACTIVE and event in p.hooks:
                try:
                    results.append(p.hooks[event](data))
                except Exception:
                    pass
        return results

    def execute_command(self, command: str, *args) -> Optional[Any]:
        for p in self._plugins.values():
            if p.state == PluginState.ACTIVE and command in p.commands:
                return p.commands[command](*args)
        return None

    def set_config(self, plugin_id: str, key: str, value: Any) -> bool:
        p = self._plugins.get(plugin_id)
        if p:
            p.config[key] = value
            return True
        return False

    def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        return self._plugins.get(plugin_id)

    def list_active(self) -> List[Plugin]:
        return [p for p in self._plugins.values() if p.state == PluginState.ACTIVE]

    def stats(self) -> dict:
        active = sum(1 for p in self._plugins.values() if p.state == PluginState.ACTIVE)
        hooks = sum(len(pids) for pids in self._hooks.values())
        return {'plugins': self.plugin_count, 'active': active, 'hooks': hooks}
