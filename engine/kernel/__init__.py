"""Kernel — Heart of BridEngine."""
from .event_loop import EventReactor, EventBus, TaskScheduler
from .ecs import Entity, Component, System, World
from .modules import Module, ModuleLoader
from .profiler import PerfMonitor
from .config import EngineConfig
from .log import setup_logging, get_logger

try:
    from engine.net import protocol  # re-export for compat
except ImportError:
    pass
