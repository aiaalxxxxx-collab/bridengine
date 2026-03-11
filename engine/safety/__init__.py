"""Safety subsystem — Canary, Dead Man's Switch."""
try:
    from .canary import Canary, CanaryConfig, CanaryState, EscalationLevel
except ImportError:
    pass
