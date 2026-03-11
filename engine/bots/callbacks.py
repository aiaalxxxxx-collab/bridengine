""""Callback Queries — handle inline button presses."""
import time


class CallbackQuery:
    def __init__(self, query_id, from_user, data, message=None):
        self.id = query_id
        self.from_user = from_user
        self.data = data
        self.message = message
        self.answered = False

    def answer(self, text=None, show_alert=False):
        self.answered = True
        return {
            "callback_query_id": self.id,
            "text": text,
            "show_alert": show_alert,
        }


class CallbackRouter:
    def __init__(self):
        self._handlers = {}

    def register(self, prefix, handler):
        self._handlers[prefix] = handler

    def dispatch(self, callback: CallbackQuery):
        for prefix, handler in self._handlers.items():
            if callback.data.startswith(prefix):
                return handler(callback)
        return None
