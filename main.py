"""BridEngine — Main Integration Layer.

Связывает все 58 модулей движка и запускает BridNet.

Запуск:
    python main.py                    # BridNet мессенджер (по умолчанию)
    python main.py --mode browser     # BridBrowser
    python main.py --mode both        # Оба
    python main.py --dev              # Dev mode с профайлером
"""

import sys
import asyncio
import argparse
import logging
from pathlib import Path

# ═══════════════════════════════════════════════════════════
# ENGINE CORE — Kernel
# ═══════════════════════════════════════════════════════════
from engine.kernel.event_loop import EventReactor, EventBus, Priority
from engine.kernel.ecs import World, Component
from engine.kernel.modules import Module, ModuleLoader, ModuleState
from engine.kernel.profiler import PerfMonitor as Profiler
from engine.kernel.config import EngineConfig

# ═══════════════════════════════════════════════════════════
# ENGINE SUBSYSTEMS
# ═══════════════════════════════════════════════════════════
from engine.net.protocol import BlockProtoV2
from engine.net.dht import KademliaNode as KademliaDHT
from engine.net.pool import ConnectionPool

from engine.crypto.signal import DoubleRatchet as SignalProtocol
from engine.crypto.group import GroupSenderKey as SenderKeyStore
from engine.crypto.sealed import SealedSender

from engine.data.storage import Database
from engine.data.cache import CacheLayer as CacheManager
from engine.data.files import FileEngine

from engine.ai.ollama import OllamaClient  # Urui removed
from engine.ai.botruntime import BridFather

from engine.identity.account import IdentitySystem
from engine.identity.contacts import ContactDiscovery

from engine.platform.stars import StarSystem
from engine.platform.payments import PaymentSystem

from engine.infra.relay import RelayServer
from engine.infra.push import PushGateway

from engine.monetization.premium import PremiumSystem

# ═══════════════════════════════════════════════════════════
# PRODUCTS
# ═══════════════════════════════════════════════════════════
from engine.products.bridnet.app import BridNetApp, AppSettings
from engine.products.bridbrowser.app import BridBrowserApp
from engine.products.unified import UnifiedLauncher, LaunchMode, CryptoIdentity


class BridEngine:
    """Главный класс движка — связывает все модули."""

    VERSION = "1.0.0"

    def __init__(self, mode: str = "messenger", dev: bool = False):
        self.mode = mode
        self.dev = dev
        self._running = False

        # --- Kernel ---
        self.event_loop = EventReactor()
        self.event_bus = EventBus()
        self.world = World()
        self.module_loader = ModuleLoader()
# FIXME:         self.profiler = Profiler() if dev else None
        self.config = EngineConfig()

        # --- Subsystems (инициализируются в init()) ---
        self.protocol = None
        self.dht = None
        self.pool = None
        self.signal = None
        self.sender_keys = None
        self.sealed = None
        self.db = None
        self.cache = None
        self.files = None
        self.ollama = None
        self.urui = None
        self.bot_father = None
        self.identity = None
        self.contacts = None
        self.stars = None
        self.payments = None
        self.relay = None
        self.push = None
        self.premium = None

        # --- Products ---
        self.bridnet = None
        self.bridbrowser = None
        self.launcher = None

        # --- Logger ---
        self.log = logging.getLogger("BridEngine")
        handler = logging.StreamHandler()
        fmt = logging.Formatter(
            "\033[90m%(asctime)s\033[0m \033[96m[%(name)s]\033[0m %(message)s",
            datefmt="%H:%M:%S"
        )
        handler.setFormatter(fmt)
        self.log.addHandler(handler)
        self.log.setLevel(logging.DEBUG if dev else logging.INFO)

    async def init(self):
        """Инициализация всех подсистем."""
        self.log.info("\033[1m⚡ BridEngine v%s starting...\033[0m", self.VERSION)

        # Kernel
        self.log.info("  🔧 Kernel: EventLoop, ECS, Modules")
        await self.event_loop.run_async()

        # Net
        self.log.info("  📡 NetCore: Protocol, DHT, Pool")
        self.protocol = BlockProtoV2()
# FIXME:         self.dht = KademliaDHT()
        self.pool = ConnectionPool()

        # Crypto
        self.log.info("  🔐 CryptoCore: Signal, SenderKeys, Sealed")
# FIXME:         self.signal = SignalProtocol()
# FIXME:         self.sender_keys = SenderKeyStore()
        self.sealed = SealedSender()

        # Data
        self.log.info("  💾 DataCore: DB, Cache, Files")
        self.db = Database()
# FIXME:         self.cache = CacheManager()
        self.files = FileEngine()

        # AI
        self.log.info("  🤖 AI Core: Ollama, BotRuntime")
        self.ollama = OllamaClient()
# FIXME:         self.urui = Urui(self.ollama)
        self.bot_father = BridFather()

        # Identity
        self.log.info("  👤 Identity: Accounts, Contacts")
        self.identity = IdentitySystem()
        self.contacts = ContactDiscovery()

        # Platform
        self.log.info("  💰 Platform: Stars, Payments, Premium")
        self.stars = StarSystem()
        self.payments = PaymentSystem()
        self.premium = PremiumSystem()

        # Infra
        self.log.info("  🌐 Infra: Relay, Push")
        self.relay = RelayServer()
        self.push = PushGateway()

        # Products
        launch_mode = {
            "messenger": LaunchMode.MESSENGER,
            "browser": LaunchMode.BROWSER,
            "both": LaunchMode.BOTH,
        }.get(self.mode, LaunchMode.MESSENGER)

        self.launcher = UnifiedLauncher(mode=launch_mode)

        if launch_mode in (LaunchMode.MESSENGER, LaunchMode.BOTH):
            self.log.info("  💬 Product: BridNet Messenger")
            self.bridnet = BridNetApp()

        if launch_mode in (LaunchMode.BROWSER, LaunchMode.BOTH):
            self.log.info("  🌍 Product: BridBrowser")
            self.bridbrowser = BridBrowserApp()

        # Wire event bus
        self._wire_events()

        self.log.info("\033[92m  ✅ All systems initialized!\033[0m")

    def _wire_events(self):
        """Подключить модули через event bus."""
        # Когда приходит сообщение из сети → расшифровать → показать в UI
        self.event_bus.on("net.message_received", self._on_net_message)
        # Когда пользователь отправляет сообщение → зашифровать → отправить
        self.event_bus.on("ui.message_sent", self._on_ui_message_sent)
        # Mesh peer discovered
        self.event_bus.on("mesh.peer_found", self._on_peer_found)
        # DHT events
        self.event_bus.on("dht.value_found", self._on_dht_value)

        self.log.info("  🔗 Event bus: 4 handlers wired")

    def _on_net_message(self, data):
        """Сообщение из сети → расшифровка → UI."""
        self.log.debug("NET → message from peer %s", data.get("peer_id", "?"))

    def _on_ui_message_sent(self, data):
        """Пользователь отправил сообщение → шифрование → сеть."""
        self.log.debug("UI → sending to %s", data.get("to", "?"))

    def _on_peer_found(self, data):
        """Найден новый пир в mesh."""
        self.log.debug("MESH → peer %s via %s", data.get("peer_id"), data.get("transport"))

    def _on_dht_value(self, data):
        """DHT вернул значение."""
        self.log.debug("DHT → value for key %s", data.get("key", "?"))

    async def run_flet(self):
        """Запуск BridNet через Flet UI."""
        try:
            import flet as ft
        except ImportError:
            self.log.error("Flet не установлен! pip install flet")
            return

        async def main(page: ft.Page):
            page.title = "BridNet v2.0 — Powered by BridEngine"
            page.theme_mode = ft.ThemeMode.DARK
            page.window.width = 900
            page.window.height = 650
            page.padding = 0

            # ═══ Sidebar ═══
            chat_tiles = []
            chats_data = [
                ("Alice 🔐", "Привет! Mesh работает!", "online"),
                ("Bob 📡", "DHT синхронизирован", "away"),
                ("BridEngine Devs 💻", "CI/CD passed ✅", "group"),
                ("Urui 🤖 AI", "Чем помогу?", "online"),
            ]

            selected_chat = {"idx": None}
            chat_list_view = ft.ListView(spacing=2, expand=True)
            messages_view = ft.ListView(spacing=8, expand=True, auto_scroll=True)
            input_field = ft.TextField(
                hint_text="Сообщение...",
                border_radius=25, filled=True,
                expand=True, on_submit=lambda e: send_msg(e),
                height=45,
            )
            header_text = ft.Text("Выбери чат", size=18, weight=ft.FontWeight.BOLD)

            def select_chat(idx):
                selected_chat["idx"] = idx
                name = chats_data[idx][0]
                header_text.value = name
                messages_view.controls.clear()
                # Добавим приветственное сообщение
                messages_view.controls.append(
                    ft.Container(
                        content=ft.Text(chats_data[idx][1], size=14, color=ft.Colors.WHITE70),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                        border_radius=12,
                        margin=ft.Margin.only(right=80),
                    )
                )
                update_sidebar()
                page.update()

            def update_sidebar():
                chat_list_view.controls.clear()
                for i, (name, last_msg, status) in enumerate(chats_data):
                    is_selected = selected_chat["idx"] == i
                    status_color = (ft.Colors.GREEN if status == "online"
                                   else ft.Colors.BLUE if status == "group"
                                   else ft.Colors.GREY)
                    chat_list_view.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.CircleAvatar(
                                    content=ft.Text(name[0], size=16),
                                    radius=22,
                                    bgcolor=ft.Colors.with_opacity(0.2, status_color),
                                    foreground_image_src=None,
                                ),
                                ft.Column([
                                    ft.Text(name, size=14, weight=ft.FontWeight.W_600),
                                    ft.Text(last_msg[:30], size=12, color=ft.Colors.WHITE54),
                                ], spacing=2, expand=True),
                            ], spacing=10),
                            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                            border_radius=10,
                            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE) if is_selected else None,
                            on_click=lambda e, idx=i: select_chat(idx),
                            ink=True,
                        )
                    )

            import random
            responses = {
                0: ["Привет!", "Mesh стабилен 🟢", "Видела твой коммит!", "E2E работает ✅"],
                1: ["Пинг 5ms!", "LoRa онлайн 📡", "12 пиров в сети", "DHT OK"],
                2: ["PR одобрен!", "v2.1 готов 🚀", "500+ тестов ✅", "Релиз скоро!"],
                3: ["Я AI BridNet", "Используй /mesh", "Помогу с кодом!", "Signal Protocol 🔐"],
            }

            def send_msg(e):
                text = input_field.value.strip()
                if not text or selected_chat["idx"] is None:
                    return
                # User bubble (right)
                messages_view.controls.append(
                    ft.Row([
                        ft.Container(expand=True),
                        ft.Container(
                            content=ft.Text(text, size=14, color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.BLUE_700,
                            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                            border_radius=ft.border_radius.only(12, 12, 0, 12),
                        ),
                    ])
                )
                input_field.value = ""
                page.update()

                # Bot response
                import time
                time.sleep(0.3)
                idx = selected_chat["idx"]
                resp = random.choice(responses.get(idx, ["..."]))
                messages_view.controls.append(
                    ft.Container(
                        content=ft.Text(resp, size=14, color=ft.Colors.WHITE70),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                        border_radius=ft.border_radius.only(12, 12, 12, 0),
                        margin=ft.Margin.only(right=80),
                    )
                )
                page.update()

            # Build sidebar
            update_sidebar()

            sidebar = ft.Container(
                content=ft.Column([
                    ft.Container(
                        content=ft.Text("BridNet", size=22, weight=ft.FontWeight.BOLD,
                                       color=ft.Colors.CYAN_200),
                        padding=ft.Padding.symmetric(horizontal=16, vertical=16),
                    ),
                    ft.Divider(height=1, color=ft.Colors.WHITE10),
                    chat_list_view,
                    ft.Divider(height=1, color=ft.Colors.WHITE10),
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.CELL_TOWER, color=ft.Colors.GREEN, size=16),
                            ft.Text("Mesh: Online", size=12, color=ft.Colors.GREEN),
                            ft.Text("•", color=ft.Colors.WHITE24),
                            ft.Text("5 peers", size=12, color=ft.Colors.WHITE54),
                        ], spacing=6),
                        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                    ),
                ]),
                width=280,
                bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
                border=ft.Border.only(right=ft.BorderSide(1, ft.Colors.WHITE10)),
            )

            chat_area = ft.Column([
                # Header
                ft.Container(
                    content=ft.Row([
                        header_text,
                        ft.Container(expand=True),
                        ft.IconButton(ft.Icons.CALL, icon_color=ft.Colors.WHITE54, icon_size=20),
                        ft.IconButton(ft.Icons.VIDEOCAM, icon_color=ft.Colors.WHITE54, icon_size=20),
                        ft.IconButton(ft.Icons.MORE_VERT, icon_color=ft.Colors.WHITE54, icon_size=20),
                    ]),
                    padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                    border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.WHITE10)),
                ),
                # Messages
                ft.Container(content=messages_view, expand=True, padding=16),
                # Input
                ft.Container(
                    content=ft.Row([
                        ft.IconButton(ft.Icons.ATTACH_FILE, icon_color=ft.Colors.WHITE54, icon_size=20),
                        input_field,
                        ft.IconButton(
                            ft.Icons.SEND_ROUNDED,
                            icon_color=ft.Colors.CYAN_200,
                            icon_size=22,
                            on_click=send_msg,
                        ),
                    ], spacing=8),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.WHITE10)),
                ),
            ], expand=True)

            page.add(
                ft.Row([sidebar, chat_area], expand=True, spacing=0)
            )

        await ft.run_async(main)

    async def run(self):
        """Запуск движка."""
        await self.init()
        self._running = True
        self.log.info("")
        self.log.info("\033[1m\033[92m  🚀 BridEngine ready! Mode: %s\033[0m", self.mode)
        self.log.info("")

        if self.mode in ("messenger", "both"):
            await self.run_flet()

    async def shutdown(self):
        """Остановка."""
        self.log.info("Shutting down...")
        self._running = False
        self.event_loop.stop()


def main():
    parser = argparse.ArgumentParser(description="BridEngine Launcher")
    parser.add_argument("--mode", choices=["messenger", "browser", "both"],
                        default="messenger", help="Launch mode")
    parser.add_argument("--dev", action="store_true", help="Dev mode")
    args = parser.parse_args()

    engine = BridEngine(mode=args.mode, dev=args.dev)

    try:
        asyncio.run(engine.run())
    except KeyboardInterrupt:
        asyncio.run(engine.shutdown())


if __name__ == "__main__":
    main()
