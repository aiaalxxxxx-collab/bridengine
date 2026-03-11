#!/usr/bin/env python3
"""
BridEngine TIER 7 — 100 HARDCORE TESTS
BLOCK 5: PLATFORM & INTEGRATION (#51-60)
"""
import time, os, sys

t0 = time.time()
P, F, E = 0, 0, []

def test(name):
    def dec(fn):
        global P, F
        try:
            fn(); P += 1; print(f"  \u2705 {name}")
        except Exception as e:
            F += 1; E.append(f"{name}: {e}"); print(f"  \u274c {name}: {e}")
    return dec

print("=" * 58)
print("  BRIDENGINE TIER 7 \u2014 100 HARDCORE TESTS")
print("  BLOCK 5: PLATFORM & INTEGRATION (#51-60)")
print("=" * 58)

# ═══ #51 PLUGIN SYSTEM ═══
print("\n--- #51 PLUGIN SYSTEM ---")
from engine.platform.plugins import PluginManager, PluginMeta, PluginState

@test("PG01. Register plugin")
def _():
    pm = PluginManager()
    meta = PluginMeta("TestPlugin", "1.0", "Aysen", permissions=["messages"])
    p = pm.register(meta)
    assert p and pm.plugin_count == 1

@test("PG02. Invalid permission rejected")
def _():
    pm = PluginManager()
    meta = PluginMeta("Bad", "1.0", "x", permissions=["root_access"])
    assert pm.register(meta) is None

@test("PG03. Load + activate")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("P1", "1.0", "x"))
    pm.load(p.plugin_id); pm.activate(p.plugin_id)
    assert p.state == PluginState.ACTIVE

@test("PG04. Dependency check")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("Child", "1.0", "x", dependencies=["Parent"]))
    assert not pm.load(p.plugin_id)  # Parent not active

@test("PG05. Hook system")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("H", "1.0", "x"))
    results = []
    pm.add_hook(p.plugin_id, "on_message", lambda: results.append("fired"))
    pm.load(p.plugin_id); pm.activate(p.plugin_id)
    pm.trigger_hook("on_message")
    assert results == ["fired"]

@test("PG06. Deactivate removes hooks")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("H", "1.0", "x"))
    pm.add_hook(p.plugin_id, "evt", lambda: "x")
    pm.load(p.plugin_id); pm.activate(p.plugin_id)
    pm.deactivate(p.plugin_id)
    assert pm.trigger_hook("evt") == []

@test("PG07. Remove plugin")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("R", "1.0", "x"))
    pm.remove(p.plugin_id)
    assert pm.plugin_count == 0

@test("PG08. Max plugins enforced")
def _():
    pm = PluginManager(); pm._max_plugins = 2
    pm.register(PluginMeta("A", "1.0", "x"))
    pm.register(PluginMeta("B", "1.0", "x"))
    assert pm.register(PluginMeta("C", "1.0", "x")) is None

@test("PG09. Plugin config")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("C", "1.0", "x"))
    pm.set_config(p.plugin_id, "theme", "dark")
    assert p.config["theme"] == "dark"

@test("PG10. Permission check")
def _():
    pm = PluginManager()
    p = pm.register(PluginMeta("P", "1.0", "x", permissions=["messages", "ai"]))
    assert pm.has_permission(p.plugin_id, "messages")
    assert not pm.has_permission(p.plugin_id, "wallet")

# ═══ #52 BOT API ═══
print("\n--- #52 BOT API ---")
from engine.platform.bot_api import Bot

@test("BT01. Create bot")
def _():
    bot = Bot("TestBot", owner="aysen")
    assert bot.info.name == "TestBot" and not bot.is_running

@test("BT02. Register command")
def _():
    bot = Bot("B"); bot.start()
    bot.add_command("ping", lambda msg: "pong!", "Ping test")
    assert bot.command_count == 1

@test("BT03. Process command")
def _():
    bot = Bot("B"); bot.start()
    bot.add_command("ping", lambda msg: "pong!")
    assert bot.process_message("/ping", "user1") == "pong!"

@test("BT04. Admin-only command")
def _():
    bot = Bot("B", owner="admin1"); bot.start()
    bot.add_command("ban", lambda msg: "banned!", admin_only=True)
    assert bot.process_message("/ban", "admin1") == "banned!"
    assert "Admin only" in bot.process_message("/ban", "random")

@test("BT05. Auto-reply")
def _():
    bot = Bot("B"); bot.start()
    bot.add_auto_reply("hello", "Hi there!")
    assert bot.process_message("hello world", "u1") == "Hi there!"

@test("BT06. Message handler fallback")
def _():
    bot = Bot("B"); bot.start()
    bot.on_message(lambda msg: f"Echo: {msg.text}")
    assert bot.process_message("random text", "u1") == "Echo: random text"

@test("BT07. Bot stopped → None")
def _():
    bot = Bot("B")
    bot.add_command("ping", lambda msg: "pong!")
    assert bot.process_message("/ping", "u1") is None

@test("BT08. Command with args")
def _():
    bot = Bot("B"); bot.start()
    bot.add_command("echo", lambda msg: " ".join(msg.args))
    assert bot.process_message("/echo hello world", "u1") == "hello world"

@test("BT09. Help text")
def _():
    bot = Bot("B"); bot.start()
    bot.add_command("ping", lambda m: "p", "Ping test")
    bot.add_command("help", lambda m: "h", "Show help")
    assert "ping" in bot.help_text() and "help" in bot.help_text()

@test("BT10. Stats tracking")
def _():
    bot = Bot("B"); bot.start()
    bot.add_command("x", lambda m: "y")
    bot.process_message("/x", "u1"); bot.process_message("text", "u2")
    assert bot.messages_processed == 2

# ═══ #53 WEBHOOKS ═══
print("\n--- #53 WEBHOOK SYSTEM ---")
from engine.platform.webhooks import WebhookManager, WebhookEvent, WebhookState

@test("WH01. Register webhook")
def _():
    wm = WebhookManager()
    wh = wm.register("https://example.com/hook", [WebhookEvent.MESSAGE_NEW])
    assert wh and wm.webhook_count == 1

@test("WH02. Trigger webhook")
def _():
    wm = WebhookManager()
    wm.register("https://ex.com", [WebhookEvent.MESSAGE_NEW])
    triggered = wm.trigger(WebhookEvent.MESSAGE_NEW, {"text": "hello"})
    assert triggered == 1

@test("WH03. Event filter")
def _():
    wm = WebhookManager()
    wm.register("https://ex.com", [WebhookEvent.CALL_START])
    triggered = wm.trigger(WebhookEvent.MESSAGE_NEW, {"text": "hello"})
    assert triggered == 0

@test("WH04. Pause/resume")
def _():
    wm = WebhookManager()
    wh = wm.register("https://ex.com", [WebhookEvent.MESSAGE_NEW])
    wm.pause(wh.webhook_id)
    assert wm.trigger(WebhookEvent.MESSAGE_NEW, {}) == 0
    wm.resume(wh.webhook_id)
    assert wm.trigger(WebhookEvent.MESSAGE_NEW, {}) == 1

@test("WH05. Interceptor fires")
def _():
    payloads = []
    wm = WebhookManager()
    wh = wm.register("https://ex.com", [WebhookEvent.USER_JOIN])
    wm.set_interceptor(wh.webhook_id, lambda p: payloads.append(p))
    wm.trigger(WebhookEvent.USER_JOIN, {"user": "alice"})
    assert len(payloads) == 1

@test("WH06. Delivery log")
def _():
    wm = WebhookManager()
    wm.register("https://ex.com", [WebhookEvent.MESSAGE_NEW])
    wm.trigger(WebhookEvent.MESSAGE_NEW, {"a": 1})
    assert len(wm.get_deliveries()) == 1

@test("WH07. Remove webhook")
def _():
    wm = WebhookManager()
    wh = wm.register("https://ex.com", [WebhookEvent.MESSAGE_NEW])
    assert wm.remove(wh.webhook_id) and wm.webhook_count == 0

@test("WH08. Secret generated")
def _():
    wm = WebhookManager()
    wh = wm.register("https://ex.com", [WebhookEvent.MESSAGE_NEW])
    assert len(wh.secret) == 24

@test("WH09. Trigger count")
def _():
    wm = WebhookManager()
    wh = wm.register("https://ex.com", [WebhookEvent.FILE_SHARED])
    wm.trigger(WebhookEvent.FILE_SHARED, {}); wm.trigger(WebhookEvent.FILE_SHARED, {})
    assert wh.trigger_count == 2

@test("WH10. Stats")
def _():
    wm = WebhookManager()
    wm.register("https://ex.com", [WebhookEvent.PAYMENT])
    wm.trigger(WebhookEvent.PAYMENT, {"amount": 10})
    s = wm.stats()
    assert s['webhooks'] == 1 and s['triggered'] == 1

# ═══ #54 RATE LIMITER ═══
print("\n--- #54 RATE LIMITER ---")
from engine.platform.ratelimit import RateLimiter, LimitScope, TokenBucket

@test("RL01. Allow within limit")
def _():
    rl = RateLimiter()
    rl.add_limit("messages", 5, 10.0)
    assert rl.check("messages", "user1").allowed

@test("RL02. Block over limit")
def _():
    rl = RateLimiter()
    rl.add_limit("messages", 3, 60.0)
    for _ in range(3): rl.check("messages", "u1")
    assert not rl.check("messages", "u1").allowed

@test("RL03. Remaining count")
def _():
    rl = RateLimiter()
    rl.add_limit("api", 10, 60.0)
    r = rl.check("api", "u1")
    assert r.remaining == 9

@test("RL04. Per-user isolation")
def _():
    rl = RateLimiter()
    rl.add_limit("msg", 2, 60.0)
    rl.check("msg", "u1"); rl.check("msg", "u1")
    assert not rl.check("msg", "u1").allowed
    assert rl.check("msg", "u2").allowed  # different user

@test("RL05. Token bucket")
def _():
    rl = RateLimiter()
    tb = rl.get_bucket("api", capacity=5, refill_rate=10.0)
    assert tb.consume(3) and tb.tokens == 2

@test("RL06. Token bucket empty")
def _():
    tb = TokenBucket(3, 1.0)
    tb.consume(3)
    assert not tb.consume(1)

@test("RL07. Reset limit")
def _():
    rl = RateLimiter()
    rl.add_limit("x", 1, 60.0)
    rl.check("x", "u1")
    rl.reset("x", "u1")
    assert rl.check("x", "u1").allowed

@test("RL08. Disabled → allow all")
def _():
    rl = RateLimiter()
    rl.add_limit("x", 1, 60.0)
    rl.disable()
    for _ in range(100): assert rl.check("x", "u1").allowed

@test("RL09. Usage tracking")
def _():
    rl = RateLimiter()
    rl.add_limit("x", 10, 60.0)
    rl.check("x", "u1"); rl.check("x", "u1"); rl.check("x", "u1")
    assert rl.get_usage("x", "u1") == 3

@test("RL10. Stats")
def _():
    rl = RateLimiter()
    rl.add_limit("a", 2, 60.0)
    rl.check("a", "u1"); rl.check("a", "u1"); rl.check("a", "u1")
    s = rl.stats()
    assert s['allowed'] == 2 and s['denied'] == 1

# ═══ #55 CONFIG SYSTEM ═══
print("\n--- #55 CONFIGURATION SYSTEM ---")
from engine.platform.config import ConfigManager

@test("CF01. Set and get")
def _():
    c = ConfigManager()
    c.set("theme", "dark")
    assert c.get("theme") == "dark"

@test("CF02. Defaults")
def _():
    c = ConfigManager(defaults={"lang": "en"})
    assert c.get("lang") == "en"

@test("CF03. Override priority")
def _():
    c = ConfigManager(defaults={"x": 1})
    c.set("x", 2); c.override("x", 3)
    assert c.get("x") == 3

@test("CF04. Type-safe getters")
def _():
    c = ConfigManager(); c.set("port", "8080"); c.set("debug", "true")
    assert c.get_int("port") == 8080
    assert c.get_bool("debug") is True

@test("CF05. Validator")
def _():
    c = ConfigManager()
    c.add_validator("port", lambda v: isinstance(v, int) and 1 <= v <= 65535)
    assert c.set("port", 8080)
    assert not c.set("port", -1)

@test("CF06. Change listener")
def _():
    changes = []
    c = ConfigManager()
    c.on_change("theme", lambda k, old, new: changes.append((old, new)))
    c.set("theme", "dark")
    assert changes == [(None, "dark")]

@test("CF07. Freeze config")
def _():
    c = ConfigManager(); c.set("x", 1); c.freeze()
    assert not c.set("x", 2) and c.get("x") == 1

@test("CF08. Export/import JSON")
def _():
    c = ConfigManager(); c.set("a", 1); c.set("b", "hello")
    exported = c.export_json()
    c2 = ConfigManager(); c2.import_json(exported)
    assert c2.get("a") == 1

@test("CF09. Delete key")
def _():
    c = ConfigManager(); c.set("x", 1)
    assert c.delete("x") and c.get("x") is None

@test("CF10. Keys + to_dict")
def _():
    c = ConfigManager(defaults={"a": 1}); c.set("b", 2)
    assert "a" in c.keys() and "b" in c.keys()
    assert c.to_dict() == {"a": 1, "b": 2}

# ═══ #56 EVENT BUS ═══
print("\n--- #56 EVENT BUS ---")
from engine.platform.events import EventBus, EventPriority

@test("EV01. Subscribe + emit")
def _():
    bus = EventBus()
    received = []
    bus.on("test", lambda e: received.append(e.data))
    bus.emit("test", "hello")
    assert received == ["hello"]

@test("EV02. Priority ordering")
def _():
    bus = EventBus(); order = []
    bus.on("evt", lambda e: order.append("low"), EventPriority.LOW)
    bus.on("evt", lambda e: order.append("high"), EventPriority.HIGH)
    bus.emit("evt")
    assert order == ["high", "low"]

@test("EV03. Once handler fires once")
def _():
    bus = EventBus(); count = [0]
    bus.once("evt", lambda e: count.__setitem__(0, count[0] + 1))
    bus.emit("evt"); bus.emit("evt")
    assert count[0] == 1

@test("EV04. Unsubscribe")
def _():
    bus = EventBus()
    fn = lambda e: None
    bus.on("evt", fn)
    assert bus.off("evt", fn) == 1

@test("EV05. Middleware can cancel")
def _():
    bus = EventBus(); received = []
    bus.add_middleware(lambda e: setattr(e, 'cancelled', True))
    bus.on("evt", lambda e: received.append(1))
    bus.emit("evt")
    assert received == []

@test("EV06. Event history")
def _():
    bus = EventBus()
    bus.on("x", lambda e: None)
    bus.emit("x", "a"); bus.emit("x", "b")
    assert len(bus.history()) == 2

@test("EV07. Handler count")
def _():
    bus = EventBus()
    bus.on("x", lambda e: None); bus.on("x", lambda e: None)
    assert bus.handler_count("x") == 2

@test("EV08. Filter function")
def _():
    bus = EventBus(); received = []
    bus.on("msg", lambda e: received.append(e.data),
           filter_fn=lambda e: e.data and e.data.get("important"))
    bus.emit("msg", {"important": False})
    bus.emit("msg", {"important": True})
    assert len(received) == 1

@test("EV09. Disabled bus")
def _():
    bus = EventBus(); bus.disable()
    assert bus.emit("x") == 0

@test("EV10. Stats")
def _():
    bus = EventBus()
    bus.on("a", lambda e: None); bus.on("b", lambda e: None)
    bus.emit("a"); bus.emit("b"); bus.emit("a")
    s = bus.stats()
    assert s['emitted'] == 3 and s['event_types'] == 2

# ═══ #57 LOGGING ═══
print("\n--- #57 STRUCTURED LOGGING ---")
from engine.platform.logging import Logger, LogLevel

@test("LG01. Log info message")
def _():
    log = Logger("test")
    log.info("Server started"); log.info("Connected")
    assert log.entry_count == 2

@test("LG02. Log levels")
def _():
    log = Logger()
    log.debug("d"); log.info("i"); log.error("e")
    assert log.entry_count == 3

@test("LG03. Level filter")
def _():
    log = Logger(); log.set_level(LogLevel.WARNING)
    log.debug("d"); log.info("i"); log.warning("w"); log.error("e")
    assert log.entry_count == 2  # warning + error

@test("LG04. Search logs")
def _():
    log = Logger()
    log.info("User connected"); log.info("Message sent"); log.error("Connection failed")
    results = log.search("connect")
    assert len(results) == 2

@test("LG05. JSON export")
def _():
    log = Logger("app")
    log.info("test")
    j = log.export_json()
    import json; data = json.loads(j)
    assert len(data) == 1 and data[0]['level'] == 'INFO'

@test("LG06. Log handler callback")
def _():
    entries = []
    log = Logger(); log.add_handler(lambda e: entries.append(e))
    log.info("test")
    assert len(entries) == 1

@test("LG07. Mute module")
def _():
    log = Logger()
    log.mute_module("noisy")
    log._log(LogLevel.INFO, "msg", module="noisy")
    log._log(LogLevel.INFO, "msg", module="clean")
    assert log.entry_count == 1

@test("LG08. Error count")
def _():
    log = Logger()
    log.info("ok"); log.error("fail"); log.critical("crash")
    assert log.error_count() == 2

@test("LG09. Entry data")
def _():
    log = Logger()
    log.info("request", method="GET", path="/api")
    assert log.entry_count == 1

@test("LG10. Stats by level")
def _():
    log = Logger()
    log.info("a"); log.info("b"); log.error("c")
    s = log.stats()
    assert s['levels']['INFO'] == 2 and s['levels']['ERROR'] == 1

# ═══ #58 HEALTH MONITOR ═══
print("\n--- #58 HEALTH MONITOR ---")
from engine.platform.health import HealthMonitor, HealthStatus

@test("HM01. Uptime tracking")
def _():
    hm = HealthMonitor()
    assert hm.uptime > 0

@test("HM02. Register + run check")
def _():
    hm = HealthMonitor()
    hm.register_check("db", lambda: (HealthStatus.HEALTHY, "OK"))
    results = hm.run_checks()
    assert results["db"].status == HealthStatus.HEALTHY

@test("HM03. Overall status — all healthy")
def _():
    hm = HealthMonitor()
    hm.register_check("a", lambda: (HealthStatus.HEALTHY, "ok"))
    hm.register_check("b", lambda: (HealthStatus.HEALTHY, "ok"))
    hm.run_checks()
    assert hm.overall_status == HealthStatus.HEALTHY

@test("HM04. Overall status — one unhealthy")
def _():
    hm = HealthMonitor()
    hm.register_check("a", lambda: (HealthStatus.HEALTHY, "ok"))
    hm.register_check("b", lambda: (HealthStatus.UNHEALTHY, "down"))
    hm.run_checks()
    assert hm.overall_status == HealthStatus.UNHEALTHY

@test("HM05. Metrics tracking")
def _():
    hm = HealthMonitor()
    hm.set_metric("memory_used_mb", 256)
    hm.set_metric("active_connections", 42)
    m = hm.get_metrics()
    assert m.memory_used_mb == 256 and m.active_connections == 42

@test("HM06. Threshold warnings")
def _():
    hm = HealthMonitor()
    hm.set_metric("memory_used_mb", 1024)
    warnings = hm.check_thresholds()
    assert "memory_high" in warnings

@test("HM07. Status callback")
def _():
    alerts = []
    hm = HealthMonitor()
    hm.on_status(HealthStatus.UNHEALTHY, lambda r: alerts.append("alert"))
    hm.register_check("fail", lambda: (HealthStatus.UNHEALTHY, "bad"))
    hm.run_checks()
    assert len(alerts) == 1

@test("HM08. Check history")
def _():
    hm = HealthMonitor()
    hm.register_check("x", lambda: (HealthStatus.HEALTHY, "ok"))
    hm.run_checks(); hm.run_checks()
    assert len(hm.get_history()) == 2

@test("HM09. Exception in check → unhealthy")
def _():
    hm = HealthMonitor()
    hm.register_check("crash", lambda: (_ for _ in ()).throw(Exception("boom")))
    results = hm.run_checks()
    assert results["crash"].status == HealthStatus.UNHEALTHY

@test("HM10. Is healthy shortcut")
def _():
    hm = HealthMonitor()
    hm.register_check("ok", lambda: (HealthStatus.HEALTHY, "fine"))
    hm.run_checks()
    assert hm.is_healthy()

# ═══ #59 MIGRATIONS ═══
print("\n--- #59 DATA MIGRATIONS ---")
from engine.platform.migrations import MigrationManager, MigrationState

@test("MG01. Add migration")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "Init schema", lambda: None)
    assert mm.migration_count == 1 and mm.pending_count == 1

@test("MG02. Run migrations")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "Init", lambda: None)
    mm.add("1.1.0", "Add users", lambda: None)
    assert mm.migrate() == 2 and mm.current_version == "1.1.0"

@test("MG03. Skip already applied")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "Init", lambda: None)
    mm.migrate()
    assert mm.migrate() == 0  # nothing pending

@test("MG04. Rollback")
def _():
    state = {"table": False}
    mm = MigrationManager()
    mm.add("1.0.0", "Create table",
           lambda: state.__setitem__("table", True),
           lambda: state.__setitem__("table", False))
    mm.migrate()
    assert mm.rollback(1) == 1 and mm.current_version == "0.0.0"

@test("MG05. Migrate to specific version")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "v1", lambda: None)
    mm.add("2.0.0", "v2", lambda: None)
    mm.add("3.0.0", "v3", lambda: None)
    mm.migrate_to("2.0.0")
    assert mm.current_version == "2.0.0" and mm.pending_count == 1

@test("MG06. Failed migration stops")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "ok", lambda: None)
    mm.add("2.0.0", "fail", lambda: (_ for _ in ()).throw(Exception("boom")))
    mm.add("3.0.0", "skip", lambda: None)
    mm.migrate()
    assert mm.current_version == "1.0.0" and mm.pending_count == 1

@test("MG07. Migration history")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "v1", lambda: None)
    mm.migrate()
    h = mm.get_history()
    assert len(h) == 1 and h[0][0] == "up"

@test("MG08. List applied/pending")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "v1", lambda: None)
    mm.add("2.0.0", "v2", lambda: None)
    mm.migrate_to("1.0.0")
    assert len(mm.list_applied()) == 1 and len(mm.list_pending()) == 1

@test("MG09. Reset all")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "v1", lambda: None); mm.migrate()
    mm.reset()
    assert mm.current_version == "0.0.0" and mm.pending_count == 1

@test("MG10. Stats")
def _():
    mm = MigrationManager()
    mm.add("1.0.0", "v1", lambda: None); mm.add("2.0.0", "v2", lambda: None)
    mm.migrate()
    s = mm.stats()
    assert s['applied'] == 2 and s['version'] == "2.0.0"

# ═══ #60 API GATEWAY ═══
print("\n--- #60 API GATEWAY ---")
from engine.platform.gateway import APIGateway, HttpMethod, Request, Response

@test("GW01. Register route")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.GET, "/health", lambda r: {"status": "ok"})
    assert gw.route_count == 1

@test("GW02. Handle GET request")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.GET, "/api/v1/ping", lambda r: {"pong": True})
    req = Request(HttpMethod.GET, "/api/v1/ping")
    resp = gw.handle(req)
    assert resp.ok and resp.body == {"pong": True}

@test("GW03. 404 for unknown route")
def _():
    gw = APIGateway()
    req = Request(HttpMethod.GET, "/api/v1/unknown")
    assert gw.handle(req).status == 404

@test("GW04. Auth required")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.POST, "/api/v1/secret", lambda r: "ok", auth_required=True)
    req = Request(HttpMethod.POST, "/api/v1/secret")
    assert gw.handle(req).status == 401

@test("GW05. Auth with user_id passes")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.POST, "/api/v1/secret", lambda r: "ok", auth_required=True)
    req = Request(HttpMethod.POST, "/api/v1/secret", user_id="aysen")
    assert gw.handle(req).ok

@test("GW06. Global middleware")
def _():
    gw = APIGateway()
    log = []
    gw.add_middleware(lambda r: log.append(r.path))
    gw.route(HttpMethod.GET, "/api/v1/test", lambda r: "ok")
    gw.handle(Request(HttpMethod.GET, "/api/v1/test"))
    assert len(log) == 1

@test("GW07. API key registration")
def _():
    gw = APIGateway()
    gw.register_api_key("key123", "user1")
    assert gw.verify_api_key("key123") == "user1"
    assert gw.verify_api_key("bad") is None

@test("GW08. Handler exception → 500")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.GET, "/api/v1/crash", lambda r: 1/0)
    resp = gw.handle(Request(HttpMethod.GET, "/api/v1/crash"))
    assert resp.status == 500

@test("GW09. Request log")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.GET, "/api/v1/x", lambda r: "ok")
    gw.handle(Request(HttpMethod.GET, "/api/v1/x"))
    assert len(gw.get_request_log()) == 1

@test("GW10. Stats")
def _():
    gw = APIGateway()
    gw.route(HttpMethod.GET, "/api/v1/a", lambda r: "ok")
    gw.handle(Request(HttpMethod.GET, "/api/v1/a"))
    gw.handle(Request(HttpMethod.GET, "/api/v1/missing"))
    s = gw.stats()
    assert s['requests'] == 2 and s['routes'] == 1

# ═══ REPORT ═══
dt = time.time() - t0
total = P + F
print()
print("=" * 58)
if E:
    print(f"  RESULTS: {P}/{total} passed in {dt:.2f}s")
    print(f"  FAILED ({F}):")
    for e in E: print(f"    \u274c {e}")
else:
    print(f"  \U0001f525 ALL {total}/100 TESTS PASSED in {dt:.2f}s")
    print(f"  \u26a1 BRIDENGINE TIER 7 \u2014 BLOCK 5 COMPLETE!")
    print(f"  \U0001f680 60/100 FEATURES! (600+ TESTS)")
print("=" * 58)
