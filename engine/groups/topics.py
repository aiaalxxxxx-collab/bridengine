""""Topics — Telegram-style sub-threads in groups."""
import os, time


class Topic:
    def __init__(self, name, group_id, icon="💬"):
        self.id = os.urandom(8)
        self.group_id = group_id
        self.name = name
        self.icon = icon
        self.created = time.time()
        self.msg_count = 0


class TopicManager:
    def __init__(self):
        self._topics = {}

    def create(self, name, group_id, icon="💬"):
        t = Topic(name, group_id, icon)
        self._topics[t.id] = t
        return t

    def get_topics(self, group_id):
        return [t for t in self._topics.values() if t.group_id == group_id]

    def delete(self, topic_id):
        self._topics.pop(topic_id, None)
