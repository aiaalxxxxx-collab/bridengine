"""BridEngine Ghost Mode + Panic — stealth, wipe, tripwire."""
import os, shutil, time, logging
from typing import Optional

log = logging.getLogger("privacy.ghost")

class GhostMode:
    def __init__(self, db):
        self.db = db
        self.active = False
        self.hide_typing = True
        self.hide_read = True
        self.hide_online = True
        self.fake_offline = False

    def enable(self):
        self.active = True
        self.hide_typing = True
        self.hide_read = True
        self.hide_online = True
        log.info("ghost mode ON")

    def disable(self):
        self.active = False
        log.info("ghost mode OFF")

    def should_send_typing(self) -> bool:
        return not (self.active and self.hide_typing)

    def should_send_read(self) -> bool:
        return not (self.active and self.hide_read)

    def get_presence(self) -> str:
        if self.active and self.hide_online:
            return "offline"
        return "online"

class PanicButton:
    def __init__(self, db_path: str, data_dir: str):
        self.db_path = db_path
        self.data_dir = data_dir
        self.armed = False
        self.trigger_phrase: Optional[str] = None

    def arm(self, trigger_phrase: str = None):
        self.armed = True
        self.trigger_phrase = trigger_phrase
        log.warning("panic button ARMED")

    def trigger(self):
        if not self.armed:
            return
        log.critical("PANIC — wiping all data")
        if os.path.exists(self.db_path):
            with open(self.db_path, "wb") as f:
                f.write(os.urandom(os.path.getsize(self.db_path)))
            os.remove(self.db_path)
        if os.path.exists(self.data_dir):
            shutil.rmtree(self.data_dir, ignore_errors=True)
        self.armed = False

    def check_message(self, text: str) -> bool:
        if self.trigger_phrase and self.trigger_phrase in text:
            self.trigger()
            return True
        return False

class Tripwire:
    def __init__(self):
        self.enabled = False
        self.max_failed_pins = 3
        self.failed_count = 0
        self._on_trip = None

    def on_failed_pin(self):
        self.failed_count += 1
        if self.enabled and self.failed_count >= self.max_failed_pins:
            log.warning("TRIPWIRE triggered!")
            if self._on_trip:
                self._on_trip()
            self.failed_count = 0

    def set_callback(self, fn):
        self._on_trip = fn
