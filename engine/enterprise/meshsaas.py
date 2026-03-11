"""
BridEngine Feature #99 — Mesh Network as a Service
Sell mesh coverage to enterprises. SaaS model.
"""
import time, hashlib, os
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from enum import Enum

class PlanTier(Enum):
    STARTER = "starter"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"

class NodeStatus(Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"

@dataclass
class MeshNode:
    node_id: str
    name: str
    tenant_id: str
    lat: float = 0.0
    lon: float = 0.0
    status: NodeStatus = NodeStatus.ONLINE
    bandwidth_mbps: float = 10.0
    uptime_pct: float = 100.0
    messages_relayed: int = 0

@dataclass
class Tenant:
    tenant_id: str
    company: str
    plan: PlanTier
    max_nodes: int
    monthly_price: float
    nodes: List[str] = field(default_factory=list)
    created: float = field(default_factory=time.time)
    total_paid: float = 0.0

class MeshSaaS:
    PLAN_LIMITS = {
        PlanTier.STARTER: {"nodes": 5, "price": 49.0},
        PlanTier.BUSINESS: {"nodes": 50, "price": 299.0},
        PlanTier.ENTERPRISE: {"nodes": 500, "price": 999.0},
    }

    def __init__(self):
        self._tenants: Dict[str, Tenant] = {}
        self._nodes: Dict[str, MeshNode] = {}
        self._counter = 0
        self._revenue: float = 0.0

    @property
    def tenant_count(self) -> int:
        return len(self._tenants)

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    def create_tenant(self, company: str, plan: PlanTier) -> Tenant:
        self._counter += 1
        tid = hashlib.sha256(f"tenant:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:12]
        limits = self.PLAN_LIMITS[plan]
        tenant = Tenant(tenant_id=tid, company=company, plan=plan,
                        max_nodes=limits["nodes"], monthly_price=limits["price"])
        self._tenants[tid] = tenant
        return tenant

    def add_node(self, tenant_id: str, name: str, lat: float = 0, lon: float = 0) -> Optional[MeshNode]:
        t = self._tenants.get(tenant_id)
        if not t or len(t.nodes) >= t.max_nodes:
            return None
        self._counter += 1
        nid = hashlib.sha256(f"node:{self._counter}:{os.urandom(4).hex()}".encode()).hexdigest()[:10]
        node = MeshNode(node_id=nid, name=name, tenant_id=tenant_id, lat=lat, lon=lon)
        self._nodes[nid] = node
        t.nodes.append(nid)
        return node

    def remove_node(self, node_id: str) -> bool:
        node = self._nodes.get(node_id)
        if not node:
            return False
        t = self._tenants.get(node.tenant_id)
        if t and node_id in t.nodes:
            t.nodes.remove(node_id)
        del self._nodes[node_id]
        return True

    def set_node_status(self, node_id: str, status: NodeStatus) -> bool:
        n = self._nodes.get(node_id)
        if n:
            n.status = status
            return True
        return False

    def relay_message(self, node_id: str) -> bool:
        n = self._nodes.get(node_id)
        if n and n.status == NodeStatus.ONLINE:
            n.messages_relayed += 1
            return True
        return False

    def process_billing(self, tenant_id: str) -> float:
        t = self._tenants.get(tenant_id)
        if not t:
            return 0.0
        t.total_paid += t.monthly_price
        self._revenue += t.monthly_price
        return t.monthly_price

    def upgrade_plan(self, tenant_id: str, new_plan: PlanTier) -> bool:
        t = self._tenants.get(tenant_id)
        if not t:
            return False
        limits = self.PLAN_LIMITS[new_plan]
        t.plan = new_plan
        t.max_nodes = limits["nodes"]
        t.monthly_price = limits["price"]
        return True

    def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        return self._tenants.get(tenant_id)

    def get_tenant_nodes(self, tenant_id: str) -> List[MeshNode]:
        t = self._tenants.get(tenant_id)
        if not t:
            return []
        return [self._nodes[nid] for nid in t.nodes if nid in self._nodes]

    def get_online_nodes(self) -> List[MeshNode]:
        return [n for n in self._nodes.values() if n.status == NodeStatus.ONLINE]

    def stats(self) -> dict:
        online = sum(1 for n in self._nodes.values() if n.status == NodeStatus.ONLINE)
        relayed = sum(n.messages_relayed for n in self._nodes.values())
        return {'tenants': self.tenant_count, 'nodes': self.node_count,
                'online': online, 'revenue': self._revenue, 'relayed': relayed}
