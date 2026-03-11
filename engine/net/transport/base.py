import enum,time
from abc import ABC,abstractmethod
from dataclasses import dataclass
from typing import Callable,Optional

class TransportType(enum.Enum):
    TCP="tcp";BLE="ble";WIFI_DIRECT="wifi_direct";LORA="lora";TOR="tor";HTTP="http";WEBSOCKET="websocket";DNS="dns"

class TransportState(enum.Enum):
    STOPPED="stopped";STARTING="starting";RUNNING="running";ERROR="error"

@dataclass
class TransportStats:
    tx_packets:int=0;rx_packets:int=0;tx_bytes:int=0;rx_bytes:int=0;errors:int=0;avg_latency_ms:float=0.0;last_activity:float=0.0
    def record_tx(s,sz):s.tx_packets+=1;s.tx_bytes+=sz;s.last_activity=time.monotonic()
    def record_rx(s,sz):s.rx_packets+=1;s.rx_bytes+=sz;s.last_activity=time.monotonic()

class Transport(ABC):
    def __init__(s,tt):s.transport_type=tt;s.state=TransportState.STOPPED;s.stats=TransportStats();s._on_message=None;s._on_peer=None
    @abstractmethod
    async def start(s,**kw)->bool:...
    @abstractmethod
    async def stop(s):...
    @abstractmethod
    async def send(s,peer_id:bytes,data:bytes)->bool:...
    @abstractmethod
    def is_available(s)->bool:...
    def on_message(s,cb):s._on_message=cb
    def on_peer_discovered(s,cb):s._on_peer=cb
    def _emit_message(s,pid,data):
        s.stats.record_rx(len(data))
        if s._on_message:s._on_message(pid,data)
    def _emit_peer(s,pid,name):
        if s._on_peer:s._on_peer(pid,name,s.transport_type.value)
    @property
    def is_running(s):return s.state==TransportState.RUNNING
