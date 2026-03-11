"""Redirect: protocol lives in engine.net.protocol, not engine.kernel."""
# This file exists so `from engine.kernel import protocol` works
# by re-exporting from the real location.
from engine.net import protocol  # noqa: F401
