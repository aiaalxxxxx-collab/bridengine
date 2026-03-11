"""DUNGEON 8: AI CORE - Boss 36: BOT RUNTIME."""

import time
import json
import hashlib
import secrets
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, Any
from enum import Enum


class BotError(Exception):
    """Base bot error."""
    pass

class InvalidTokenError(BotError):
    """Bad bot token."""
    pass

class BotNotFoundError(BotError):
    """Bot not found."""
    pass


class UpdateType(Enum):
    MESSAGE = "message"
    CALLBACK_QUERY = "callback_query"
    INLINE_QUERY = "inline_query"
    COMMAND = "command"


@dataclass
class User:
    """Telegram-like user."""
    id: int
    username: str = ""
    first_name: str = ""
    last_name: str = ""
    is_bot: bool = False

    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.last_name]
        return " ".join(p for p in parts if p)


@dataclass
class Chat:
    """Chat/conversation."""
    id: int
    type: str = "private"  # private, group, supergroup, channel
    title: str = ""


@dataclass
class InlineButton:
    """Inline keyboard button."""
    text: str
    callback_data: str = ""
    url: str = ""

    def to_dict(self) -> dict:
        d = {"text": self.text}
        if self.callback_data:
            d["callback_data"] = self.callback_data
        if self.url:
            d["url"] = self.url
        return d


@dataclass
class InlineKeyboard:
    """Inline keyboard markup."""
    rows: List[List[InlineButton]] = field(default_factory=list)

    def add_row(self, *buttons: InlineButton):
        self.rows.append(list(buttons))
        return self

    def to_dict(self) -> dict:
        return {
            "inline_keyboard": [
                [btn.to_dict() for btn in row]
                for row in self.rows
            ]
        }

    @property
    def button_count(self) -> int:
        return sum(len(row) for row in self.rows)


@dataclass
class BotMessage:
    """A message in the bot system."""
    message_id: int
    chat: Chat
    sender: User
    text: str = ""
    date: float = field(default_factory=time.time)
    reply_markup: Optional[InlineKeyboard] = None

    @property
    def is_command(self) -> bool:
        return self.text.startswith("/")

    @property
    def command(self) -> str:
        if not self.is_command:
            return ""
        return self.text.split()[0].split("@")[0]

    @property
    def command_args(self) -> str:
        if not self.is_command:
            return ""
        parts = self.text.split(maxsplit=1)
        return parts[1] if len(parts) > 1 else ""


@dataclass
class CallbackQuery:
    """Callback from inline button press."""
    id: str
    sender: User
    message: BotMessage
    data: str = ""


@dataclass
class Update:
    """Bot update (incoming event)."""
    update_id: int
    type: UpdateType
    message: Optional[BotMessage] = None
    callback_query: Optional[CallbackQuery] = None


class CommandHandler:
    """Handles bot commands."""

    def __init__(self):
        self._handlers: Dict[str, Callable] = {}
        self._message_handler: Optional[Callable] = None
        self._callback_handler: Optional[Callable] = None

    def command(self, cmd: str):
        """Decorator to register command handler."""
        def wrapper(func: Callable):
            self._handlers[cmd] = func
            return func
        return wrapper

    def on_message(self, func: Callable):
        """Register handler for non-command messages."""
        self._message_handler = func
        return func

    def on_callback(self, func: Callable):
        """Register callback query handler."""
        self._callback_handler = func
        return func

    def get_handler(self, command: str) -> Optional[Callable]:
        return self._handlers.get(command)

    @property
    def registered_commands(self) -> List[str]:
        return list(self._handlers.keys())

    async def dispatch(self, update: Update):
        """Dispatch update to appropriate handler."""
        if update.type == UpdateType.COMMAND and update.message:
            cmd = update.message.command
            handler = self._handlers.get(cmd)
            if handler:
                await handler(update.message)
        elif update.type == UpdateType.MESSAGE and update.message:
            if self._message_handler:
                await self._message_handler(update.message)
        elif update.type == UpdateType.CALLBACK_QUERY and update.callback_query:
            if self._callback_handler:
                await self._callback_handler(update.callback_query)


@dataclass
class BotInfo:
    """Bot registration info."""
    id: int
    username: str
    token: str
    owner_id: int
    created: float = field(default_factory=time.time)
    is_active: bool = True


class BridFather:
    """Bot management system (like BotFather)."""

    def __init__(self):
        self._bots: Dict[str, BotInfo] = {}
        self._next_id = 1000

    def create_bot(self, username: str, owner_id: int) -> BotInfo:
        """Create a new bot (/newbot)."""
        if not username.endswith("bot") and not username.endswith("Bot"):
            raise BotError("Bot username must end with 'bot' or 'Bot'")

        for bot in self._bots.values():
            if bot.username == username:
                raise BotError(f"Username @{username} is already taken")

        token = self._generate_token(self._next_id)
        bot = BotInfo(
            id=self._next_id,
            username=username,
            token=token,
            owner_id=owner_id
        )
        self._bots[token] = bot
        self._next_id += 1
        return bot

    def get_bot(self, token: str) -> BotInfo:
        """Get bot by token."""
        if token not in self._bots:
            raise InvalidTokenError("Invalid bot token")
        return self._bots[token]

    def revoke_token(self, token: str) -> str:
        """Revoke and regenerate bot token."""
        bot = self.get_bot(token)
        del self._bots[token]
        new_token = self._generate_token(bot.id)
        bot.token = new_token
        self._bots[new_token] = bot
        return new_token

    def delete_bot(self, token: str):
        """Delete a bot."""
        if token in self._bots:
            del self._bots[token]

    @property
    def bot_count(self) -> int:
        return len(self._bots)

    def _generate_token(self, bot_id: int) -> str:
        """Generate bot API token."""
        random_part = secrets.token_hex(16)
        return f"{bot_id}:{random_part}"


class BotSandbox:
    """Isolated bot execution environment."""

    def __init__(self, bot_info: BotInfo, max_messages_per_sec: int = 30,
                 max_memory_mb: int = 64):
        self.bot_info = bot_info
        self.max_messages_per_sec = max_messages_per_sec
        self.max_memory_mb = max_memory_mb
        self.handler = CommandHandler()
        self._sent_messages: List[BotMessage] = []
        self._updates: List[Update] = []
        self._message_counter = 0
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def sent_count(self) -> int:
        return len(self._sent_messages)

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def send_message(self, chat_id: int, text: str,
                     reply_markup: Optional[InlineKeyboard] = None) -> BotMessage:
        """Bot sends a message (sendMessage API)."""
        self._message_counter += 1
        msg = BotMessage(
            message_id=self._message_counter,
            chat=Chat(id=chat_id),
            sender=User(id=self.bot_info.id, username=self.bot_info.username, is_bot=True),
            text=text,
            reply_markup=reply_markup
        )
        self._sent_messages.append(msg)
        return msg

    def simulate_update(self, text: str, user_id: int = 1,
                        chat_id: int = 1, username: str = "testuser") -> Update:
        """Simulate incoming message for testing."""
        self._message_counter += 1
        msg = BotMessage(
            message_id=self._message_counter,
            chat=Chat(id=chat_id),
            sender=User(id=user_id, username=username),
            text=text
        )
        update_type = UpdateType.COMMAND if msg.is_command else UpdateType.MESSAGE
        update = Update(
            update_id=len(self._updates) + 1,
            type=update_type,
            message=msg
        )
        self._updates.append(update)
        return update

    def get_updates(self, offset: int = 0, limit: int = 100) -> List[Update]:
        """Get pending updates (getUpdates API)."""
        return self._updates[offset:offset + limit]

    def clear_updates(self):
        self._updates.clear()
