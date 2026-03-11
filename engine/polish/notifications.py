""""Notification System — desktop notifs, DND, categories, quick reply."""
import time


class NotificationManager:
    def __init__(self):
        self.dnd = False
        self.dnd_schedule = None  # (start_hour, end_hour)
        self._per_chat = {}  # chat_id -> settings
        self.badge_count = 0

    def notify(self, chat_id, title, body, sound=True):
        if self.dnd or self._is_dnd_time():
            return False

        chat_settings = self._per_chat.get(chat_id, {})
        if chat_settings.get("muted"):
            return False

        self.badge_count += 1

        try:
            from plyer import notification
            notification.notify(
                title=title, message=body[:200],
                app_name="BridNet", timeout=5,
            )
            return True
        except Exception:
            return False

    def _is_dnd_time(self):
        if not self.dnd_schedule:
            return False
        hour = time.localtime().tm_hour
        start, end = self.dnd_schedule
        if start <= end:
            return start <= hour < end
        return hour >= start or hour < end

    def mute_chat(self, chat_id, until=None):
        self._per_chat[chat_id] = {"muted": True, "until": until}

    def unmute_chat(self, chat_id):
        self._per_chat.pop(chat_id, None)

    def set_dnd(self, start_hour=None, end_hour=None):
        if start_hour is not None:
            self.dnd_schedule = (start_hour, end_hour)
        else:
            self.dnd = True

    def clear_badge(self):
        self.badge_count = 0
