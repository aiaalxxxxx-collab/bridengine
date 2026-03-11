"""
BOSS 1: EVENT REACTOR
asyncio event loop с приоритетными очередями, pub/sub, tick system.
"""
import asyncio, time, uuid, traceback
from enum import IntEnum
from typing import Any, Callable, Coroutine, Dict, List, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import heapq


class Priority(IntEnum):
    URGENT = 0
    NORMAL = 10
    BULK = 20


@dataclass(order=True)
class PriorityTask:
    priority: int
    sort_index: int = field(compare=True)
    coro: Coroutine = field(compare=False)
    timeout: Optional[float] = field(default=None, compare=False)
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()), compare=False)


class EventBus:
    """Pub/Sub: engine.emit('msg:received', data) / engine.on('msg:received', handler)"""
    def __init__(self):
        self._listeners: Dict[str, List[Callable]] = defaultdict(list)
        self._once_listeners: Dict[str, List[Callable]] = defaultdict(list)
        self._event_count = 0

    def on(self, event: str, handler: Callable):
        self._listeners[event].append(handler)

    def once(self, event: str, handler: Callable):
        self._once_listeners[event].append(handler)

    def off(self, event: str, handler: Callable):
        if handler in self._listeners[event]:
            self._listeners[event].remove(handler)

    async def emit(self, event: str, *args, **kwargs):
        self._event_count += 1
        for handler in self._listeners.get(event, []):
            try:
                result = handler(*args, **kwargs)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                print(f"[EventBus] Error in '{event}': {e}")
                traceback.print_exc()
        for handler in self._once_listeners.pop(event, []):
            try:
                result = handler(*args, **kwargs)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                print(f"[EventBus] Once error in '{event}': {e}")

    @property
    def event_count(self) -> int:
        return self._event_count


class TaskScheduler:
    """submit_task(coro, priority, timeout) -> task_id"""
    def __init__(self):
        self._queue: List[PriorityTask] = []
        self._counter = 0
        self._running = False
        self._completed = 0
        self._failed = 0

    def submit(self, coro: Coroutine, priority: Priority = Priority.NORMAL, timeout: Optional[float] = None) -> str:
        task = PriorityTask(priority=priority, sort_index=self._counter, coro=coro, timeout=timeout)
        self._counter += 1
        heapq.heappush(self._queue, task)
        return task.task_id

    async def run(self):
        self._running = True
        while self._running:
            if self._queue:
                ptask = heapq.heappop(self._queue)
                try:
                    if ptask.timeout:
                        await asyncio.wait_for(ptask.coro, timeout=ptask.timeout)
                    else:
                        await ptask.coro
                    self._completed += 1
                except asyncio.TimeoutError:
                    self._failed += 1
                except asyncio.CancelledError:
                    break
                except Exception:
                    self._failed += 1
            else:
                await asyncio.sleep(0.001)

    def stop(self):
        self._running = False

    @property
    def stats(self) -> dict:
        return {"queued": len(self._queue), "completed": self._completed, "failed": self._failed}


class TickSystem:
    """60fps UI tick + 1fps background tick."""
    def __init__(self, event_bus: EventBus):
        self._bus = event_bus
        self._running = False
        self._ui_fps = 60
        self._frame_count = 0

    async def run(self):
        self._running = True
        ui_interval = 1.0 / self._ui_fps
        last_bg = time.monotonic()
        while self._running:
            t0 = time.monotonic()
            await self._bus.emit("tick:ui", dt=ui_interval, frame=self._frame_count)
            self._frame_count += 1
            if t0 - last_bg >= 1.0:
                await self._bus.emit("tick:bg", dt=t0 - last_bg)
                last_bg = t0
            elapsed = time.monotonic() - t0
            await asyncio.sleep(max(0, ui_interval - elapsed))

    def stop(self):
        self._running = False


class EventReactor:
    """Главный реактор: event loop + bus + scheduler + ticks + graceful shutdown."""
    def __init__(self):
        self.bus = EventBus()
        self.scheduler = TaskScheduler()
        self.ticks = TickSystem(self.bus)
        self._running = False
        self._startup_tasks = []
        self._shutdown_handlers = []

    def on_startup(self, coro_func: Callable):
        self._startup_tasks.append(coro_func)

    def on_shutdown(self, handler: Callable):
        self._shutdown_handlers.append(handler)

    async def _run_internal(self):
        self._running = True
        for task_func in self._startup_tasks:
            try:
                await task_func()
            except Exception as e:
                print(f"[Reactor] Startup error: {e}")
        await self.bus.emit("engine:started")
        tick_task = asyncio.create_task(self.ticks.run())
        sched_task = asyncio.create_task(self.scheduler.run())
        try:
            await asyncio.gather(tick_task, sched_task)
        except asyncio.CancelledError:
            pass

    async def shutdown(self):
        print("[Reactor] Shutting down...")
        self._running = False
        self.ticks.stop()
        self.scheduler.stop()
        for handler in self._shutdown_handlers:
            try:
                result = handler()
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                print(f"[Reactor] Shutdown error: {e}")
        await self.bus.emit("engine:shutdown")

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._run_internal())
        except KeyboardInterrupt:
            loop.run_until_complete(self.shutdown())
        finally:
            loop.close()

    async def run_async(self):
        await self._run_internal()

# Sync emit for non-async contexts
def _emit_sync_patch(bus, event, *args, **kwargs):
    import asyncio
    for cb in bus._listeners.get(event, []):
        if not asyncio.iscoroutinefunction(cb):
            cb(*args, **kwargs)

EventBus.emit_sync = _emit_sync_patch
