""""Panic Button — delete all data instantly."""
import os, shutil


class PanicButton:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir

    def trigger(self):
        deleted = []

        # Delete database
        db_path = os.path.join(self.data_dir, "bridnet.db")
        if os.path.exists(db_path):
            os.remove(db_path)
            deleted.append("database")

        # Delete keys
        keys_dir = os.path.join(self.data_dir, "keys")
        if os.path.exists(keys_dir):
            shutil.rmtree(keys_dir)
            deleted.append("keys")

        # Delete media cache
        cache_dir = os.path.join(self.data_dir, "cache")
        if os.path.exists(cache_dir):
            shutil.rmtree(cache_dir)
            deleted.append("cache")

        # Delete stories
        stories_dir = os.path.join(self.data_dir, "stories")
        if os.path.exists(stories_dir):
            shutil.rmtree(stories_dir)
            deleted.append("stories")

        return deleted

    @property
    def targets(self):
        return ["database", "keys", "cache", "stories", "downloads"]
