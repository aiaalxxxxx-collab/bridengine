""""Mesh Map — visualize peers, connections, transport types."""
import math


class MeshNode:
    def __init__(self, peer_id, x=0, y=0, transport="tcp"):
        self.id = peer_id
        self.x = x
        self.y = y
        self.transport = transport
        self.connections = []
        self.pulse = 0.0


class MeshMapRenderer:
    TRANSPORT_COLORS = {
        "wifi": "#2ed573",
        "ble": "#7c5ce7",
        "tcp": "#ffa502",
        "relay": "#ff4757",
        "tor": "#555570",
    }

    def __init__(self):
        self.nodes = {}
        self.center_x = 400
        self.center_y = 300

    def add_node(self, peer_id, transport="tcp"):
        angle = len(self.nodes) * (2 * math.pi / max(len(self.nodes) + 1, 1))
        r = 150
        x = self.center_x + r * math.cos(angle)
        y = self.center_y + r * math.sin(angle)
        self.nodes[peer_id] = MeshNode(peer_id, x, y, transport)

    def add_connection(self, peer_a, peer_b, transport="tcp"):
        if peer_a in self.nodes:
            self.nodes[peer_a].connections.append((peer_b, transport))

    def render(self, draw, renderer, font_mgr):
        # Draw connections
        for nid, node in self.nodes.items():
            for conn_id, transport in node.connections:
                if conn_id in self.nodes:
                    other = self.nodes[conn_id]
                    color = self.TRANSPORT_COLORS.get(transport, "#888")
                    draw.line(renderer, int(node.x), int(node.y),
                             int(other.x), int(other.y), color)

        # Draw nodes
        for nid, node in self.nodes.items():
            color = self.TRANSPORT_COLORS.get(node.transport, "#888")
            draw.circle(renderer, int(node.x), int(node.y), 12, color)
            draw.text(renderer, font_mgr, nid[:4].hex() if isinstance(nid, bytes) else str(nid)[:4],
                     int(node.x)-12, int(node.y)+16, size=10, color="#f0f0f5")
