"""BridEngine Bot Commands — register and list commands."""
from dataclasses import dataclass
from typing import List, Optional, Callable


@dataclass
class BotCommand:
    command: str
    description: str
    handler: Optional[Callable] = None


class CommandRegistry:
    def __init__(self):
        self._commands: List[BotCommand] = []

    def register(self, command: str, description: str, handler=None):
        self._commands.append(BotCommand(command, description, handler))

    def get(self, command: str) -> Optional[BotCommand]:
        for c in self._commands:
            if c.command == command:
                return c
        return None

    def handle(self, text: str, user_id: bytes = b"") -> Optional[str]:
        if not text.startswith("/"):
            return None
        cmd = text.split()[0][1:]
        bc = self.get(cmd)
        if bc and bc.handler:
            return bc.handler(text, user_id)
        return f"Unknown command: /{cmd}"

    def format_help(self) -> str:
        lines = []
        for c in self._commands:
            lines.append(f"/{c.command} — {c.description}")
        return "\n".join(lines)

    @property
    def count(self) -> int:
        return len(self._commands)
