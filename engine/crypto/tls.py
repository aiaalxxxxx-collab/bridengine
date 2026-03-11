""""BridEngine TLS — transport-level encryption for TCP."""
import ssl
import os


def create_server_context(certfile=None, keyfile=None) -> ssl.SSLContext:
    """Create TLS 1.3 server context."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if certfile and keyfile:
        ctx.load_cert_chain(certfile, keyfile)
    else:
        # Self-signed for mesh
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def create_client_context(ca_cert=None) -> ssl.SSLContext:
    """Create TLS 1.3 client context."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if ca_cert:
        ctx.load_verify_locations(ca_cert)
    else:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


class TLSTransport:
    """Wrap TCP connection with TLS 1.3."""

    def __init__(self, is_server=False):
        if is_server:
            self.ctx = create_server_context()
        else:
            self.ctx = create_client_context()

    def wrap(self, sock, server_hostname=None):
        return self.ctx.wrap_socket(sock, server_hostname=server_hostname)
