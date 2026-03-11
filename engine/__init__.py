""""BridNet Engine main entry point."""
import time

class BridEngine:
    def __init__(self):
        self._modules = {}
        self._running = False
        self._start_time = 0

    def init(self):
        self._running = True
        self._start_time = time.time()
        subsystems = [
            ("kernel", "engine.kernel.event_loop", ["EventBus"]),
            ("crypto", "engine.crypto.signal", ["X3DH", "DoubleRatchet"]),
            ("storage", "engine.data.storage", ["StorageEngine"]),
            ("cache", "engine.data.cache", ["CacheLayer"]),
        ]
        for name, module, classes in subsystems:
            try:
                mod = __import__(module, fromlist=classes)
                self._modules[name] = mod
            except ImportError:
                pass

    def stop(self):
        self._running = False
        self._modules.clear()

    @property
    def module_count(self):
        return len(self._modules)

    @property
    def service_count(self):
        return sum(1 for m in self._modules.values() if m is not None)

    @property
    def uptime(self):
        if not self._running: return 0
        return time.time() - self._start_time
