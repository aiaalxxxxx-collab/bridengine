"""
BridEngine Feature #52 — Bot API
Create bots for BridEngine. Commands, handlers, auto-replies.
"""
import os, time, hashlib, re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Any

@dataclass
class BotCommand:
    name: str
    description: str
    handler: Optional[Callable] = None
    usage: str = ""
    admin_only: bool = False

@dataclass
class BotMessage:
    text: str
    sender: str
    chat_id: str
    timestamp: float = field(default_factory=time.time)
    is_command: bool = False
    command: str = ""
    args: List[str] = field(default_factory=list)

@dataclass
class BotInfo:
    bot_id: str
    name: str
    description: str = ""
    avatar: str = ""
    created: float = field(default_factory=time.time)
    owner: str = ""

class Bot:
    def __init__(self, name: str, owner: str = ""):
        self._info = BotInfo(
            bot_id=hashlib.sha256(f"bot:{name}:{time.time()}".encode()).hexdigest()[:12],
            name=name, owner=owner,
        )
        self._commands: Dict[str, BotCommand] = {}
        self._handlers: Dict[str, Callable] = {}
        self._running = False
        self._messages_processed = 0
        self._prefix = "/"
        self._admins: set = {owner} if owner else set()
        self._auto_replies: Dict[str, str] = {}

    @property
    def info(self) -> BotInfo:
        return self._info

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def messages_processed(self) -> int:
        return self._messages_processed

    @property
    def command_count(self) -> int:
        return len(self._commands)

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def command(self, name: str, description: str = "", admin_only: bool = False):
        def decorator(fn):
            self._commands[name] = BotCommand(
                name=name, description=description, handler=fn, admin_only=admin_only
            )
            return fn
        return decorator

    def add_command(self, name: str, handler: Callable, description: str = "", admin_only: bool = False):
        self._commands[name] = BotCommand(name=name, description=description,
                                          handler=handler, admin_only=admin_only)

    def on_message(self, handler: Callable):
        self._handlers["message"] = handler

    def on_join(self, handler: Callable):
        self._handlers["join"] = handler

    def add_auto_reply(self, trigger: str, response: str):
        self._auto_replies[trigger.lower()] = response

    def add_admin(self, user_id: str):
        self._admins.add(user_id)

    def is_admin(self, user_id: str) -> bool:
        return user_id in self._admins

    def process_message(self, text: str, sender: str, chat_id: str = "") -> Optional[str]:
        if not self._running:
            return None
        self._messages_processed += 1
        msg = BotMessage(text=text, sender=sender, chat_id=chat_id)
        if text.startswith(self._prefix):
            parts = text[len(self._prefix):].split()
            if parts:
                cmd_name = parts[0]
                cmd = self._commands.get(cmd_name)
                if cmd and cmd.handler:
                    msg.is_command = True
                    msg.command = cmd_name
                    msg.args = parts[1:]
                    if cmd.admin_only and not self.is_admin(sender):
                        return "⛔ Admin only command"
                    return cmd.handler(msg)
        for trigger, response in self._auto_replies.items():
            if trigger in text.lower():
                return response
        handler = self._handlers.get("message")
        if handler:
            return handler(msg)
        return None

    def get_commands(self) -> List[BotCommand]:
        return list(self._commands.values())

    def help_text(self) -> str:
        lines = [f"🤖 {self._info.name} Commands:"]
        for cmd in self._commands.values():
            lines.append(f"  {self._prefix}{cmd.name} - {cmd.description}")
        return "\n".join(lines)

    def stats(self) -> dict:
        return {
            'name': self._info.name,
            'running': self._running,
            'commands': self.command_count,
            'processed': self._messages_processed,
        }
