""""Hidden Chats — PIN-protected archive."""


class HiddenChats:
    def __init__(self, pin_lock):
        self.pin_lock = pin_lock
        self._hidden = set()

    def hide(self, chat_id):
        self._hidden.add(chat_id)

    def unhide(self, chat_id, pin):
        if self.pin_lock.verify(pin):
            self._hidden.discard(chat_id)
            return True
        return False

    def is_hidden(self, chat_id):
        return chat_id in self._hidden

    def get_visible_chats(self, all_chats):
        return [c for c in all_chats if c.get("id") not in self._hidden]

    def get_hidden_chats(self, all_chats, pin):
        if not self.pin_lock.verify(pin):
            return []
        return [c for c in all_chats if c.get("id") in self._hidden]
