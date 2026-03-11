"""
BOSS 3: MODULE LOADER — Плагинная система с топологической сортировкой.
"""
import asyncio, importlib, sys, time
from typing import Any, Dict, List, Optional, Set
from enum import Enum


class ModuleState(Enum):
    UNLOADED = "unloaded"
    LOADED = "loaded"
    INITIALIZED = "initialized"
    STARTED = "started"
    STOPPED = "stopped"
    ERROR = "error"


class Module:
    """Базовый модуль. Наследуй: name, depends_on, init(), start(), stop()."""
    name: str = "unnamed"
    version: str = "0.1.0"
    depends_on: List[str] = []

    def __init__(self):
        self.state = ModuleState.UNLOADED
        self.engine = None
        self.config: Dict[str, Any] = {}
        self._load_time = 0.0

    async def init(self, engine):
        pass

    async def start(self):
        pass

    async def stop(self):
        pass

    def configure(self, config: Dict[str, Any]):
        self.config.update(config)

    def __repr__(self):
        return f"Module({self.name} v{self.version} [{self.state.value}])"


class ModuleLoader:
    """Загрузчик с разрешением зависимостей + hot reload."""
    def __init__(self, engine=None):
        self.engine = engine
        self._modules: Dict[str, Module] = {}
        self._load_order: List[str] = []
        self._dev_mode = False

    def register(self, module: Module):
        self._modules[module.name] = module

    def _topological_sort(self) -> List[str]:
        visited, order, visiting = set(), [], set()
        def dfs(name):
            if name in visiting:
                raise RuntimeError(f"Circular dependency: '{name}'")
            if name in visited:
                return
            visiting.add(name)
            module = self._modules.get(name)
            if not module:
                raise RuntimeError(f"Module '{name}' not found")
            for dep in module.depends_on:
                dfs(dep)
            visiting.discard(name)
            visited.add(name)
            order.append(name)
        for name in self._modules:
            if name not in visited:
                dfs(name)
        return order

    async def init_all(self) -> List[str]:
        self._load_order = self._topological_sort()
        for name in self._load_order:
            module = self._modules[name]
            try:
                t0 = time.monotonic()
                module.engine = self.engine
                await module.init(self.engine)
                module._load_time = time.monotonic() - t0
                module.state = ModuleState.INITIALIZED
                print(f"[ModuleLoader] {name} initialized ({module._load_time:.3f}s)")
            except Exception as e:
                module.state = ModuleState.ERROR
                print(f"[ModuleLoader] {name} init failed: {e}")
                raise
        return self._load_order

    async def start_all(self):
        for name in self._load_order:
            module = self._modules[name]
            if module.state == ModuleState.INITIALIZED:
                try:
                    await module.start()
                    module.state = ModuleState.STARTED
                except Exception as e:
                    module.state = ModuleState.ERROR
                    print(f"[ModuleLoader] {name} start failed: {e}")

    async def stop_all(self):
        for name in reversed(self._load_order):
            module = self._modules[name]
            if module.state == ModuleState.STARTED:
                try:
                    await module.stop()
                    module.state = ModuleState.STOPPED
                except Exception as e:
                    print(f"[ModuleLoader] {name} stop failed: {e}")

    async def hot_reload(self, module_name: str) -> bool:
        if not self._dev_mode:
            return False
        module = self._modules.get(module_name)
        if not module:
            return False
        try:
            if module.state == ModuleState.STARTED:
                await module.stop()
            mod_path = f"engine.{module_name}"
            if mod_path in sys.modules:
                importlib.reload(sys.modules[mod_path])
            await module.init(self.engine)
            module.state = ModuleState.INITIALIZED
            await module.start()
            module.state = ModuleState.STARTED
            return True
        except Exception:
            module.state = ModuleState.ERROR
            return False

    def get_module(self, name: str) -> Optional[Module]:
        return self._modules.get(name)

    def set_dev_mode(self, enabled: bool):
        self._dev_mode = enabled

    @property
    def loaded_modules(self) -> List[str]:
        return list(self._modules.keys())

    @property
    def module_count(self) -> int:
        return len(self._modules)

    def status(self) -> Dict[str, str]:
        return {n: m.state.value for n, m in self._modules.items()}
