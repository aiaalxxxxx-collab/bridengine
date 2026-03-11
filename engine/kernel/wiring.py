import time
import logging
import importlib
import pkgutil
from typing import Dict, List, Any
from enum import Enum

log = logging.getLogger("BridEngine")


class ModuleState(Enum):
    UNLOADED = "unloaded"
    LOADED = "loaded"
    STARTED = "started"
    STOPPED = "stopped"
    FAILED = "failed"
    SKIPPED = "skipped"


class EngineModule:
    name = "unnamed"
    depends_on = []
    optional = False

    def __init__(self):
        self.state = ModuleState.UNLOADED

    def init(self, ctx): pass
    def start(self, ctx): pass
    def stop(self, ctx): pass


class EngineContext:
    def __init__(self):
        self._services = {}
        self.config = {}

    def register(self, name, service):
        self._services[name] = service

    def get(self, name):
        return self._services.get(name)

    def has(self, name):
        return name in self._services

    @property
    def service_count(self):
        return len(self._services)


class KernelModule(EngineModule):
    name = "kernel"
    depends_on = []

    def init(self, ctx):
        import engine.kernel as kpkg
        for imp, modname, ispkg in pkgutil.iter_modules(kpkg.__path__):
            try:
                mod = importlib.import_module(f"engine.kernel.{modname}")
                if hasattr(mod, "EventLoop") and not ctx.has("event_loop"):
                    el = mod.EventLoop()
                    el.start()
                    ctx.register("event_loop", el)
                if hasattr(mod, "EventBus") and not ctx.has("event_bus"):
                    ctx.register("event_bus", mod.EventBus())
            except Exception:
                pass
        from engine.kernel.ecs import World
        ctx.register("world", World())
        from engine.kernel.profiler import PerfMonitor
        ctx.register("profiler", PerfMonitor())

    def start(self, ctx):
        log.info("  ⚡ Kernel: EventLoop + ECS + PerfMonitor")

    def stop(self, ctx):
        el = ctx.get("event_loop")
        if el and hasattr(el, "stop"):
            el.stop()


class NetModule(EngineModule):
    name = "net"
    depends_on = ["kernel"]

    def init(self, ctx):
        from engine.net.protocol import BlockProto
        from engine.net.dht import KademliaNode
        from engine.net.pool import ConnectionPool
        ctx.register("protocol", BlockProto())
        ctx.register("dht", KademliaNode())
        ctx.register("pool", ConnectionPool())

    def start(self, ctx):
        log.info("  📡 NetCore: BlockProto + Kademlia + Pool")


class CryptoModule(EngineModule):
    name = "crypto"
    depends_on = ["kernel"]

    def init(self, ctx):
        from engine.crypto.signal import DoubleRatchet
        from engine.crypto.group import SenderKeyState
        from engine.crypto.sealed import SealedSender
        ctx.register("signal", DoubleRatchet())
        ctx.register("sender_keys", SenderKeyState())
        ctx.register("sealed", SealedSender())

    def start(self, ctx):
        log.info("  🔐 CryptoCore: DoubleRatchet + SenderKeys + Sealed")


class DataModule(EngineModule):
    name = "data"
    depends_on = ["kernel"]

    def init(self, ctx):
        from engine.data.storage import Database
        from engine.data.cache import CacheLayer
        from engine.data.files import FileEngine
        ctx.register("db", Database())
        ctx.register("cache", CacheLayer())
        ctx.register("files", FileEngine())

    def start(self, ctx):
        log.info("  💾 DataCore: DB + Cache + Files")


class MediaModule(EngineModule):
    name = "media"
    depends_on = ["kernel"]
    optional = True

    def init(self, ctx):
        from engine.media.audio import AudioPipeline
        from engine.media.video import VideoPipeline
        from engine.media.player import MediaPlayer
        ctx.register("audio", AudioPipeline())
        ctx.register("video", VideoPipeline())
        ctx.register("player", MediaPlayer())

    def start(self, ctx):
        log.info("  🎵 MediaCore: Audio + Video + Player")


class AIModule(EngineModule):
    name = "ai"
    depends_on = ["kernel"]
    optional = True

    def init(self, ctx):
        from engine.ai.ollama import OllamaClient, Urui
        from engine.ai.botruntime import BridFather
        client = OllamaClient()
        ctx.register("ollama", client)
        ctx.register("urui", Urui(client))
        ctx.register("bot_father", BridFather())

    def start(self, ctx):
        log.info("  🤖 AI Core: Ollama + Urui + BotRuntime")


class IdentityModule(EngineModule):
    name = "identity"
    depends_on = ["kernel", "crypto"]

    def init(self, ctx):
        from engine.identity.account import IdentitySystem
        from engine.identity.contacts import ContactDiscovery
        ctx.register("identity", IdentitySystem())
        ctx.register("contacts", ContactDiscovery())

    def start(self, ctx):
        log.info("  👤 Identity: Accounts + Contacts")


class PlatformModule(EngineModule):
    name = "platform"
    depends_on = ["kernel", "data", "crypto"]

    def init(self, ctx):
        from engine.platform.stars import StarSystem
        from engine.platform.payments import PaymentSystem
        from engine.monetization.premium import PremiumSystem
        ctx.register("stars", StarSystem())
        ctx.register("payments", PaymentSystem())
        ctx.register("premium", PremiumSystem())

    def start(self, ctx):
        log.info("  💰 Platform: Stars + Payments + Premium")


class InfraModule(EngineModule):
    name = "infra"
    depends_on = ["kernel", "net"]

    def init(self, ctx):
        from engine.infra.relay import RelayServer
        from engine.infra.push import PushGateway
        from engine.infra.cdn import CDN
        ctx.register("relay", RelayServer())
        ctx.register("push", PushGateway())
        ctx.register("cdn", CDN())

    def start(self, ctx):
        log.info("  🌐 Infra: Relay + Push + CDN")


ALL_MODULES = [
    KernelModule, NetModule, CryptoModule, DataModule,
    MediaModule, AIModule, IdentityModule, PlatformModule, InfraModule,
]


def _topo_sort(classes):
    by_name = {c.name: c for c in classes}
    visited, order = set(), []
    def visit(n):
        if n in visited: return
        visited.add(n)
        c = by_name.get(n)
        if c:
            for d in c.depends_on: visit(d)
            order.append(c)
    for c in classes: visit(c.name)
    return order


class ModuleManager:
    def __init__(self):
        self.ctx = EngineContext()
        self._modules = {}
        self._boot_order = []

    def register_all(self, classes=None):
        for cls in _topo_sort(classes or ALL_MODULES):
            mod = cls()
            self._modules[mod.name] = mod
            self._boot_order.append(mod.name)

    def init_all(self):
        t0 = time.time()
        log.info("\033[1m⚡ BridEngine — initializing %d modules...\033[0m", len(self._modules))
        for name in self._boot_order:
            mod = self._modules[name]
            try:
                mod.init(self.ctx)
                mod.state = ModuleState.LOADED
            except ImportError as e:
                if mod.optional:
                    mod.state = ModuleState.SKIPPED
                    log.warning("  ⚠ %s skipped: %s", name, e)
                else:
                    mod.state = ModuleState.FAILED
                    log.error("  ❌ %s FAILED: %s", name, e)
            except Exception as e:
                mod.state = ModuleState.FAILED
                log.error("  ❌ %s FAILED: %s", name, e)
        ms = (time.time() - t0) * 1000
        ok = sum(1 for m in self._modules.values() if m.state in (ModuleState.LOADED, ModuleState.STARTED))
        log.info("\033[92m  ✅ Init: %d/%d modules, %d services [%.0fms]\033[0m", ok, len(self._modules), self.ctx.service_count, ms)

    def start_all(self):
        log.info("")
        for name in self._boot_order:
            mod = self._modules[name]
            if mod.state == ModuleState.LOADED:
                try:
                    mod.start(self.ctx)
                    mod.state = ModuleState.STARTED
                except Exception as e:
                    log.error("  ❌ Start %s: %s", name, e)

    def stop_all(self):
        for name in reversed(self._boot_order):
            mod = self._modules[name]
            if mod.state == ModuleState.STARTED:
                try: mod.stop(self.ctx)
                except: pass
                mod.state = ModuleState.STOPPED
        log.info("  ⏹ All modules stopped")

    @property
    def loaded_count(self):
        return sum(1 for m in self._modules.values() if m.state in (ModuleState.LOADED, ModuleState.STARTED))

    @property
    def module_names(self):
        return list(self._boot_order)