""""Profile V2 — avatar, emoji status, bio, birthday, QR, People Nearby."""
import os, time


class UserProfile:
    def __init__(self, user_id, name):
        self.id = user_id
        self.name = name
        self.avatar = None
        self.emoji_status = None
        self.bio = ""
        self.birthday = None
        self.qr_data = None
        self.custom_photo = None

    def set_avatar(self, path):
        self.avatar = path

    def set_emoji_status(self, emoji, expires=3600):
        self.emoji_status = {"emoji": emoji, "expires": time.time() + expires}

    def set_bio(self, text):
        self.bio = text[:140]

    def set_birthday(self, month, day):
        self.birthday = (month, day)

    @property
    def display_name(self):
        e = ""
        if self.emoji_status and time.time() < self.emoji_status["expires"]:
            e = f" {self.emoji_status['emoji']}"
        return f"{self.name}{e}"


class PeopleNearby:
    def __init__(self, location_mgr):
        self.loc = location_mgr

    def find(self, my_lat, my_lon, radius=500):
        return self.loc.nearby(my_lat, my_lon, radius)
