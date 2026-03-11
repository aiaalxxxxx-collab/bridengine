"""
BOSS 6: WINDOW MANAGER — Первое Окно.
SDL2 окно + OpenGL context + Input pipeline → event bus.
Кроссплатформенное: Windows/Linux/macOS.

Если SDL2 недоступен — fallback на tkinter для прототипа.
"""
import asyncio
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto


class InputType(Enum):
    KEY_DOWN = auto()
    KEY_UP = auto()
    MOUSE_DOWN = auto()
    MOUSE_UP = auto()
    MOUSE_MOVE = auto()
    MOUSE_SCROLL = auto()
    TEXT_INPUT = auto()
    WINDOW_RESIZE = auto()
    WINDOW_CLOSE = auto()
    WINDOW_FOCUS = auto()
    WINDOW_BLUR = auto()


@dataclass
class InputEvent:
    """Унифицированное событие ввода."""
    type: InputType
    key: str = ""
    x: int = 0
    y: int = 0
    dx: int = 0
    dy: int = 0
    button: int = 0
    modifiers: int = 0  # SHIFT=1, CTRL=2, ALT=4
    text: str = ""
    timestamp: float = field(default_factory=time.monotonic)

    @property
    def shift(self) -> bool:
        return bool(self.modifiers & 1)

    @property
    def ctrl(self) -> bool:
        return bool(self.modifiers & 2)

    @property
    def alt(self) -> bool:
        return bool(self.modifiers & 4)


class WindowConfig:
    """Конфиг окна."""
    def __init__(
        self,
        title: str = "BridEngine v0.1",
        width: int = 1280,
        height: int = 720,
        fullscreen: bool = False,
        resizable: bool = True,
        vsync: bool = True,
        dpi_aware: bool = True,
        min_width: int = 400,
        min_height: int = 300,
    ):
        self.title = title
        self.width = width
        self.height = height
        self.fullscreen = fullscreen
        self.resizable = resizable
        self.vsync = vsync
        self.dpi_aware = dpi_aware
        self.min_width = min_width
        self.min_height = min_height


class Window:
    """
    Кроссплатформенное окно.
    Основной бэкенд: SDL2 + OpenGL 3.3.
    Fallback: tkinter (для прототипирования без SDL2).
    """

    def __init__(self, config: WindowConfig = None, event_bus=None):
        self.config = config or WindowConfig()
        self.event_bus = event_bus
        self._running = False
        self._backend = None
        self._width = self.config.width
        self._height = self.config.height
        self._dpi_scale = 1.0
        self._focused = True
        self._input_handlers: List[Callable] = []
        self._fps_target = 60

        # Try to detect backend
        self._backend_name = self._detect_backend()

    def _detect_backend(self) -> str:
        """Определить доступный бэкенд."""
        try:
            import sdl2
            import sdl2.ext
            return "sdl2"
        except ImportError:
            pass
        try:
            import glfw
            return "glfw"
        except ImportError:
            pass
        try:
            import tkinter
            return "tkinter"
        except ImportError:
            pass
        return "headless"

    def init(self) -> bool:
        """Инициализация окна."""
        if self._backend_name == "sdl2":
            return self._init_sdl2()
        elif self._backend_name == "glfw":
            return self._init_glfw()
        elif self._backend_name == "tkinter":
            return self._init_tkinter()
        else:
            print(f"[Window] Running in headless mode (no display backend)")
            return True

    def _init_sdl2(self) -> bool:
        """SDL2 + OpenGL 3.3 Core Profile."""
        try:
            import sdl2
            import sdl2.ext
            import ctypes

            if sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO | sdl2.SDL_INIT_EVENTS) != 0:
                print(f"[Window] SDL2 init failed: {sdl2.SDL_GetError()}")
                return False

            # OpenGL attributes
            sdl2.SDL_GL_SetAttribute(sdl2.SDL_GL_CONTEXT_MAJOR_VERSION, 3)
            sdl2.SDL_GL_SetAttribute(sdl2.SDL_GL_CONTEXT_MINOR_VERSION, 3)
            sdl2.SDL_GL_SetAttribute(
                sdl2.SDL_GL_CONTEXT_PROFILE_MASK,
                sdl2.SDL_GL_CONTEXT_PROFILE_CORE
            )
            sdl2.SDL_GL_SetAttribute(sdl2.SDL_GL_DOUBLEBUFFER, 1)

            flags = sdl2.SDL_WINDOW_OPENGL | sdl2.SDL_WINDOW_SHOWN
            if self.config.resizable:
                flags |= sdl2.SDL_WINDOW_RESIZABLE
            if self.config.fullscreen:
                flags |= sdl2.SDL_WINDOW_FULLSCREEN_DESKTOP
            if self.config.dpi_aware:
                flags |= sdl2.SDL_WINDOW_ALLOW_HIGHDPI

            self._sdl_window = sdl2.SDL_CreateWindow(
                self.config.title.encode(),
                sdl2.SDL_WINDOWPOS_CENTERED,
                sdl2.SDL_WINDOWPOS_CENTERED,
                self.config.width,
                self.config.height,
                flags,
            )
            if not self._sdl_window:
                print(f"[Window] Failed to create window: {sdl2.SDL_GetError()}")
                return False

            self._gl_context = sdl2.SDL_GL_CreateContext(self._sdl_window)
            if self.config.vsync:
                sdl2.SDL_GL_SetSwapInterval(1)

            # DPI scale
            dw, dh = ctypes.c_int(), ctypes.c_int()
            sdl2.SDL_GL_GetDrawableSize(self._sdl_window, ctypes.byref(dw), ctypes.byref(dh))
            if self.config.width > 0:
                self._dpi_scale = dw.value / self.config.width

            self._backend = "sdl2"
            print(f"[Window] SDL2+OpenGL 3.3 | {self.config.width}x{self.config.height} | DPI={self._dpi_scale}")
            return True

        except Exception as e:
            print(f"[Window] SDL2 init error: {e}")
            return False

    def _init_glfw(self) -> bool:
        """GLFW fallback."""
        try:
            import glfw
            if not glfw.init():
                return False
            glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
            glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
            glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
            self._glfw_window = glfw.create_window(
                self.config.width, self.config.height,
                self.config.title, None, None
            )
            if not self._glfw_window:
                glfw.terminate()
                return False
            glfw.make_context_current(self._glfw_window)
            if self.config.vsync:
                glfw.swap_interval(1)
            self._backend = "glfw"
            print(f"[Window] GLFW+OpenGL 3.3 | {self.config.width}x{self.config.height}")
            return True
        except Exception as e:
            print(f"[Window] GLFW error: {e}")
            return False

    def _init_tkinter(self) -> bool:
        """Tkinter fallback для прототипирования."""
        try:
            import tkinter as tk
            self._tk_root = tk.Tk()
            self._tk_root.title(self.config.title)
            self._tk_root.geometry(f"{self.config.width}x{self.config.height}")
            self._tk_canvas = tk.Canvas(
                self._tk_root,
                width=self.config.width,
                height=self.config.height,
                bg="black",
            )
            self._tk_canvas.pack(fill=tk.BOTH, expand=True)
            self._tk_root.protocol("WM_DELETE_WINDOW", self._on_tk_close)
            self._backend = "tkinter"
            print(f"[Window] Tkinter fallback | {self.config.width}x{self.config.height}")
            return True
        except Exception as e:
            print(f"[Window] Tkinter error: {e}")
            return False

    def _on_tk_close(self):
        self._running = False

    def poll_events(self) -> List[InputEvent]:
        """Собрать все события ввода."""
        events = []
        if self._backend == "sdl2":
            events = self._poll_sdl2()
        elif self._backend == "tkinter":
            try:
                self._tk_root.update()
            except Exception:
                self._running = False
        return events

    def _poll_sdl2(self) -> List[InputEvent]:
        """Обработка SDL2 событий."""
        import sdl2
        import ctypes
        events = []
        event = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(ctypes.byref(event)):
            if event.type == sdl2.SDL_QUIT:
                self._running = False
                events.append(InputEvent(type=InputType.WINDOW_CLOSE))
            elif event.type == sdl2.SDL_KEYDOWN:
                events.append(InputEvent(
                    type=InputType.KEY_DOWN,
                    key=sdl2.SDL_GetKeyName(event.key.keysym.sym).decode(),
                ))
            elif event.type == sdl2.SDL_KEYUP:
                events.append(InputEvent(
                    type=InputType.KEY_UP,
                    key=sdl2.SDL_GetKeyName(event.key.keysym.sym).decode(),
                ))
            elif event.type == sdl2.SDL_MOUSEMOTION:
                events.append(InputEvent(
                    type=InputType.MOUSE_MOVE,
                    x=event.motion.x, y=event.motion.y,
                    dx=event.motion.xrel, dy=event.motion.yrel,
                ))
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN:
                events.append(InputEvent(
                    type=InputType.MOUSE_DOWN,
                    x=event.button.x, y=event.button.y,
                    button=event.button.button,
                ))
            elif event.type == sdl2.SDL_MOUSEBUTTONUP:
                events.append(InputEvent(
                    type=InputType.MOUSE_UP,
                    x=event.button.x, y=event.button.y,
                    button=event.button.button,
                ))
            elif event.type == sdl2.SDL_MOUSEWHEEL:
                events.append(InputEvent(
                    type=InputType.MOUSE_SCROLL,
                    dx=event.wheel.x, dy=event.wheel.y,
                ))
            elif event.type == sdl2.SDL_TEXTINPUT:
                events.append(InputEvent(
                    type=InputType.TEXT_INPUT,
                    text=event.text.text.decode("utf-8"),
                ))
            elif event.type == sdl2.SDL_WINDOWEVENT:
                if event.window.event == sdl2.SDL_WINDOWEVENT_RESIZED:
                    self._width = event.window.data1
                    self._height = event.window.data2
                    events.append(InputEvent(
                        type=InputType.WINDOW_RESIZE,
                        x=self._width, y=self._height,
                    ))
        return events

    def swap_buffers(self):
        """Отобразить кадр."""
        if self._backend == "sdl2":
            import sdl2
            sdl2.SDL_GL_SwapWindow(self._sdl_window)

    def destroy(self):
        """Закрыть окно."""
        if self._backend == "sdl2":
            import sdl2
            sdl2.SDL_GL_DeleteContext(self._gl_context)
            sdl2.SDL_DestroyWindow(self._sdl_window)
            sdl2.SDL_Quit()
        elif self._backend == "tkinter":
            try:
                self._tk_root.destroy()
            except Exception:
                pass
        print("[Window] Destroyed")

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def dpi_scale(self) -> float:
        return self._dpi_scale

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def backend_name(self) -> str:
        return self._backend_name
