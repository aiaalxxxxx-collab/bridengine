""""Call Links — create shareable link, join dialog."""
import os, base64, time


class CallLink:
    def __init__(self):
        self.token = base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip("=")
        self.created = time.time()
        self.active = True

    @property
    def url(self):
        return f"bridnet://call/{self.token}"

    def expire(self):
        self.active = False


class CallLinkManager:
    def __init__(self):
        self._links = {}

    def create(self) -> CallLink:
        link = CallLink()
        self._links[link.token] = link
        return link

    def join(self, token) -> bool:
        link = self._links.get(token)
        return link is not None and link.active

    def cleanup(self, max_age=3600):
        now = time.time()
        self._links = {k: v for k, v in self._links.items()
                       if now - v.created < max_age}
