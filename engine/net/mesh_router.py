"""
BridNet — Mesh Router: multi-hop message routing.
RTT scoring, transport selection, hop-by-hop forwarding.
Now with REAL send() through NetworkManager.
"""
import hashlib
import logging
import time
from typing import Optional, Dict, List

logger = logging.getLogger("bridnet.router")


class MeshRouter:
    """
    Routes messages through the mesh network.

    - Direct: peer in range → send directly
    - Multi-hop: peer not in range → forward through intermediary
    - RTT-based scoring for transport selection
    """

    def __init__(self, manager):
        self.manager = manager
        self.my_id = manager.orch.my_id

        # Known topology: node_id → set of neighbor_ids
        self._topology: Dict[str, set] = {}

        # Hop table: dest_id → next_hop_id (for multi-hop)
        self._next_hop: Dict[str, str] = {}

        # TTL for forwarded packets
        self.max_ttl = 5

    def update_topology(self, node_id: str, neighbors: List[str]):
        """Update known mesh topology."""
        self._topology[node_id] = set(neighbors)
        self._rebuild_routes()

    def _rebuild_routes(self):
        """Simple BFS to find shortest path to each known node."""
        visited = {self.my_id}
        queue = [(self.my_id, None)]
        self._next_hop = {}

        while queue:
            current, first_hop = queue.pop(0)
            for neighbor in self._topology.get(current, set()):
                if neighbor not in visited:
                    visited.add(neighbor)
                    hop = first_hop or neighbor
                    self._next_hop[neighbor] = hop
                    queue.append((neighbor, hop))

    async def route_message(self, dest_id: str, data: bytes, ttl: int = 5) -> dict:
        """
        Route message to destination.
        Direct if in range, multi-hop if not.
        """
        # Direct route available?
        if dest_id in self.manager._routes:
            result = await self.manager.send(dest_id, data)
            result["hops"] = 1
            return result

        # Multi-hop via next_hop
        next_hop = self._next_hop.get(dest_id)
        if next_hop and ttl > 0:
            # Wrap with routing header
            from engine.net.real_ble import MeshPacket
            routed = MeshPacket.create(
                MeshPacket.TYPE_MESSAGE,
                bytes.fromhex(self.my_id.ljust(16, '0'))[:8],
                bytes.fromhex(dest_id.ljust(16, '0'))[:8],
                data,
                ttl=ttl,
            )
            result = await self.manager.send(next_hop, routed)
            result["hops"] = self._estimate_hops(dest_id)
            result["via"] = next_hop[:8]
            return result

        # No route → DTN
        self.manager._store_dtn(dest_id, data)
        return {"ok": False, "transport": "dtn", "hops": -1, "dtn_stored": True}

    def _estimate_hops(self, dest_id: str) -> int:
        """Estimate hop count to destination."""
        visited = {self.my_id}
        queue = [(self.my_id, 0)]
        while queue:
            current, hops = queue.pop(0)
            if current == dest_id:
                return hops
            for neighbor in self._topology.get(current, set()):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, hops + 1))
        return -1

    def get_route_info(self, dest_id: str) -> dict:
        """Get routing info for a destination."""
        direct = dest_id in self.manager._routes
        next_hop = self._next_hop.get(dest_id)
        return {
            "dest": dest_id[:8],
            "direct": direct,
            "next_hop": next_hop[:8] if next_hop else None,
            "hops": self._estimate_hops(dest_id),
            "transports": self.manager.get_peer_routes(dest_id) if direct else [],
        }
