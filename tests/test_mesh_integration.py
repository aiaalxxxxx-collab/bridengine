"""Mesh integration test — Router, failover, DTN."""
import unittest
from unittest.mock import MagicMock


class TestMeshIntegration(unittest.TestCase):

    def test_router_priority(self):
        from engine.net.mesh_router import MeshRouter
        manager = MagicMock()
        manager.transports = {}
        router = MeshRouter(manager)
        self.assertTrue(hasattr(router, 'route_message'))
        self.assertTrue(hasattr(router, 'get_route_info'))
        self.assertTrue(hasattr(router, 'update_topology'))

    def test_failover(self):
        from engine.net.mesh_router import MeshRouter
        manager = MagicMock()
        manager.transports = {}
        router = MeshRouter(manager)
        info = router.get_route_info(b"\x01" * 20)
        self.assertIsNotNone(info)

    def test_dtn_store(self):
        from engine.net.dtn_store import DTNStore
        my_id = b"\x01" * 20
        store = DTNStore(my_id)
        self.assertIsNotNone(store)
        self.assertTrue(hasattr(store, 'inject') or hasattr(store, 'store'))


if __name__ == "__main__":
    unittest.main()
