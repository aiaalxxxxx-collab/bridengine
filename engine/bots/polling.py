""""Long Polling + Webhooks — two update delivery methods."""
import time, threading, asyncio


class LongPoller:
    """Client-side long polling for bot updates."""

    def __init__(self, api, token, timeout=30):
        self.api = api
        self.token = token
        self.timeout = timeout
        self._offset = 0
        self._running = False
        self._handler = None

    def on_update(self, handler):
        self._handler = handler

    def start(self):
        self._running = True
        def loop():
            while self._running:
                updates = self.api.get_updates(self.token, offset=self._offset)
                for u in updates:
                    if self._handler:
                        self._handler(u)
                    self._offset = u.get("update_id", 0) + 1
                time.sleep(0.5)
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def stop(self):
        self._running = False


class WebhookManager:
    """Server-side webhook push."""

    def __init__(self):
        self._hooks = {}  # bot_token -> url

    def set_webhook(self, token, url):
        self._hooks[token] = url

    def delete_webhook(self, token):
        self._hooks.pop(token, None)

    def get_webhook(self, token):
        return self._hooks.get(token)

    async def dispatch(self, token, update):
        url = self._hooks.get(token)
        if not url:
            return False
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                await s.post(url, json=update, timeout=aiohttp.ClientTimeout(total=5))
            return True
        except Exception:
            return False
