"""BridNet GUI — Main Application. Real engine integration."""
import sys, os, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import flet as ft
from gui.theme import COLORS
from gui.components.sidebar import Sidebar
from gui.components.chat_area import ChatArea
from gui.screens.mesh_dashboard import MeshDashboard
from gui.bridge import EngineBridge


class BridNetApp:
    def __init__(self, db_path="bridnet.db"):
        self.engine = EngineBridge(db_path=db_path)
        self.page = None
        self.active_chat = None
        self._refresh_timer = None

    def main(self, page: ft.Page):
        self.page = page
        page.title = "BridNet — Mesh Messenger"
        page.bgcolor = COLORS["bg_deep"]
        page.padding = 0
        page.spacing = 0
        page.window.width = 1100
        page.window.height = 700
        page.window.min_width = 800
        page.window.min_height = 500

        # Engine callbacks
        self.engine.on_message(self._on_incoming_message)
        self.engine.on_peer(self._on_peer_discovered)

        # Start mesh in background
        self.engine.start_mesh()

        self._build()
        page.update()

    def _build(self):
        chats = self.engine.get_chats()
        stats = self.engine.get_mesh_stats()

        self._sidebar = Sidebar(
            chats=chats,
            active_chat_id=None,
            on_chat_select=self._on_chat_select,
            on_new_chat=self._on_new_chat,
            on_search=self._on_search,
            my_name=self.engine.my_name,
            mesh_status=stats.get("transports", {}),
        )

        self._chat_container = ft.Container(expand=True)
        self._chat_container.content = ChatArea()

        # Navigation rail for mesh dashboard
        self._nav = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.SELECTED,
            min_width=56,
            bgcolor=COLORS["bg_sidebar"],
            indicator_color=COLORS["accent"],
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icons.CHAT_BUBBLE_OUTLINE,
                    selected_icon=ft.Icons.CHAT_BUBBLE,
                    label="Чаты",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.CELL_TOWER_OUTLINED,
                    selected_icon=ft.Icons.CELL_TOWER,
                    label="Mesh",
                ),
            ],
            on_change=self._on_nav_change,
        )

        layout = ft.Row(controls=[
            self._nav,
            self._sidebar,
            ft.VerticalDivider(width=1, color=COLORS["divider"]),
            self._chat_container,
        ], spacing=0, expand=True)

        self.page.controls.clear()
        self.page.add(layout)

    def _on_nav_change(self, e):
        idx = e.control.selected_index
        if idx == 0:
            # Chat view
            self._sidebar.visible = True
            if self.active_chat:
                self._open_chat(self.active_chat)
            else:
                self._chat_container.content = ChatArea()
            self._sidebar.update()
            self._chat_container.update()
        elif idx == 1:
            # Mesh dashboard
            self._sidebar.visible = False
            stats = self.engine.get_mesh_stats()
            self._chat_container.content = MeshDashboard(stats=stats)
            self._sidebar.update()
            self._chat_container.update()

    def _on_chat_select(self, chat):
        self.active_chat = chat
        self._open_chat(chat)

    def _open_chat(self, chat):
        chat_id = chat.get("id")
        self._sidebar.set_active(chat_id)

        # Clear unread
        if self.engine.db:
            self.engine.db.clear_unread(chat_id)

        messages = self.engine.get_messages(chat_id)
        my_id = self.engine.my_id
        my_id_str = my_id.hex() if isinstance(my_id, bytes) else str(my_id)

        self._chat_container.content = ChatArea(
            chat=chat, messages=messages, my_id=my_id_str,
            on_send=self._on_send, on_back=self._on_back,
        )
        self._chat_container.update()

    def _on_back(self):
        self.active_chat = None
        self._sidebar.set_active(None)
        self._chat_container.content = ChatArea()
        self._chat_container.update()
        self._refresh_sidebar()

    def _on_send(self, chat, text_val, reply_to=None):
        peer_id = chat.get("peer_id", "")
        chat_id = chat.get("id", "")
        self.engine.send_message(chat_id, peer_id, text_val, reply_to)

    def _on_new_chat(self):
        # TODO: dialog to select peer / create group
        pass

    def _on_search(self, query):
        # Search handled in sidebar filter
        pass

    def _on_incoming_message(self, src, msg):
        """Called from mesh thread — schedule UI update."""
        if self.page:
            self.page.run_thread(self._handle_incoming, src, msg)

    def _handle_incoming(self, src, msg):
        """Update UI with incoming message."""
        if self.active_chat and self.active_chat.get("peer_id") == src:
            chat_area = self._chat_container.content
            if hasattr(chat_area, "add_message"):
                chat_area.add_message(msg)
        self._refresh_sidebar()

    def _on_peer_discovered(self, pid, name, transport):
        if self.page:
            self.page.run_thread(self._refresh_sidebar)

    def _refresh_sidebar(self):
        chats = self.engine.get_chats()
        self._sidebar.refresh(chats)

    def cleanup(self):
        self.engine.stop()


def main():
    app = BridNetApp(db_path="bridnet.db")
    try:
        ft.app(target=app.main)
    finally:
        app.cleanup()


if __name__ == "__main__":
    main()
