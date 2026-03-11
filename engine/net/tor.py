""""Tor Transport — onion routing fallback."""
import logging
log = logging.getLogger("BridEngine.tor")


class TorTransport:
    SOCKS_PORT = 9050

    def __init__(self):
        self._available = False
        self._hidden_service = None

    def check_available(self):
        try:
            import socket
            s = socket.socket()
            s.settimeout(2)
            s.connect(("127.0.0.1", self.SOCKS_PORT))
            s.close()
            self._available = True
        except Exception:
            self._available = False
        return self._available

    async def connect(self, onion_addr, port):
        if not self._available:
            raise ConnectionError("Tor not available")
        import socks
        s = socks.socksocket()
        s.set_proxy(socks.SOCKS5, "127.0.0.1", self.SOCKS_PORT)
        s.connect((onion_addr, port))
        return s

    @property
    def available(self):
        return self._available
