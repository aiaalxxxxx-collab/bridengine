"""screen_manager.py — Screen base class + ScreenManager navigation."""
from typing import Dict, Optional


class Screen:
    """Base class for all UI screens."""

    def __init__(self, name: str = ""):
        self.name = name
        self._manager: Optional["ScreenManager"] = None

    def on_key(self, sym, mod):
        """Handle keyboard input. Override in subclass."""
        pass

    def on_text(self, text: str):
        """Handle text input. Override in subclass."""
        pass

    def on_mouse(self, x: int, y: int, button: int):
        """Handle mouse click. Override in subclass."""
        pass

    def paint(self, r):
        """Render screen. r is SDL2Backend instance. Override in subclass."""
        pass

    def navigate(self, screen_name: str):
        """Navigate to another screen."""
        if self._manager:
            self._manager.navigate(screen_name)


class ScreenManager:
    """Routes between Screen instances by name."""

    def __init__(self):
        self.screens: Dict[str, Screen] = {}
        self.current: Optional[Screen] = None
        self.history: list = []

    def register(self, screen: Screen):
        screen._manager = self
        self.screens[screen.name] = screen

    def navigate(self, name: str):
        if name in self.screens:
            if self.current:
                self.history.append(self.current.name)
            self.current = self.screens[name]

    def back(self):
        if self.history:
            name = self.history.pop()
            self.current = self.screens.get(name)
