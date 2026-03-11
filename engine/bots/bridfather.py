""""BridFather — bot creation and management (like BotFather)."""
import os, time, secrets


class Bot:
    def __init__(self, name, username, owner):
        self.id = os.urandom(8)
        self.name = name
        self.username = username
        self.owner = owner
        self.token = secrets.token_urlsafe(32)
        self.description = ""
        self.commands = []
        self.created = time.time()
        self.active = True

    def regenerate_token(self):
        self.token = secrets.token_urlsafe(32)
        return self.token


class BridFather:
    COMMANDS = {
        "/newbot": "Create a new bot",
        "/mybots": "List your bots",
        "/setname": "Change bot name",
        "/setdescription": "Set bot description",
        "/setcommands": "Set bot command list",
        "/deletebot": "Delete a bot",
        "/token": "Get/regenerate token",
    }

    def __init__(self):
        self._bots = {}

    def create_bot(self, name, username, owner) -> Bot:
        if any(b.username == username for b in self._bots.values()):
            raise ValueError(f"Username @{username} taken")
        bot = Bot(name, username, owner)
        self._bots[bot.id] = bot
        return bot

    def my_bots(self, owner):
        return [b for b in self._bots.values() if b.owner == owner]

    def get_by_token(self, token):
        for b in self._bots.values():
            if b.token == token:
                return b
        return None

    def delete_bot(self, bot_id, owner):
        bot = self._bots.get(bot_id)
        if bot and bot.owner == owner:
            del self._bots[bot_id]
            return True
        return False

    def set_commands(self, bot_id, commands):
        bot = self._bots.get(bot_id)
        if bot:
            bot.commands = commands
