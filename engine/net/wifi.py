""""WiFi mDNS discovery + TCP connection pool + UPnP."""
import asyncio, logging, time
log = logging.getLogger("BridEngine.wifi")

SERVICE_TYPE = "_blocknet._tcp.local."


class WiFiDiscovery:
    def __init__(self, peer_id, name="BridNet"):
        self.peer_id = peer_id
        self.name = name
        self.service_type = SERVICE_TYPE
        self._found = {}

    def on_found(self, name, host, port):
        self._found[name] = (host, port, time.time())

    @property
    def peers(self):
        return dict(self._found)


class TCPPool:
    def __init__(self, max_size=10, keepalive=30):
        self.max_size = max_size
        self.keepalive = keepalive
        self._conns = {}

    async def get(self, host, port):
        key = (host, port)
        if key in self._conns:
            r, w = self._conns[key]
            if not w.is_closing():
                return r, w
        r, w = await asyncio.open_connection(host, port)
        self._conns[key] = (r, w)
        return r, w

    async def close_all(self):
        for (r, w) in self._conns.values():
            w.close()
        self._conns.clear()

    @property
    def active(self):
        return len(self._conns)


class WiFiDirectGO:
    def __init__(self):
        self.is_go = False
        self.clients = []

    def become_go(self):
        self.is_go = True
        log.info("WiFi Direct GO mode")


def try_upnp(port=7780):
    try:
        import miniupnpc
        u = miniupnpc.UPnP()
        u.discoverdelay = 200
        u.discover()
        u.selectigd()
        u.addportmapping(port, 'TCP', u.lanaddr, port, 'BridNet', '')
        return True
    except Exception:
        return False
