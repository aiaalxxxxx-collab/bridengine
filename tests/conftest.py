"""Pytest conftest — skip legacy test files with custom test() decorator."""
collect_ignore = [
    "test_ble_bridge.py",
    "test_integration.py", 
    "test_network_layer.py",
    "test_production_mvp.py",
    "test_wow_features.py",
]
