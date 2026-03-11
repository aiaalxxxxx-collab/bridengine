"""BridNet — Sidebar: real DB chats, tabs, search, profile."""
import flet as ft
from gui.theme import COLORS, FONTS, ANIM_HOVER, TRANSPORT_ICONS, text


class ChatItem(ft.Container):
    def __init__(self, chat_data, is_active=False, on_click=None):
        self.chat_data = chat_data
        name = chat_data.get("title") or chat_data.get("name") or "?"
        preview = chat_data.get("last_message_text") or chat_data.get("last_message") or ""
        unread = chat_data.get("unread_count") or chat_data.get("unread") or 0
        status = chat_data.get("status", "offline")
        ts = chat_data.get("time", "")
        transport = chat_data.get("transport", "")

        dot_color = {"online": COLORS["online"], "idle": COLORS["idle"]}.get(
            status, COLORS["offline"])

        avatar = ft.Stack(
            controls=[
                ft.CircleAvatar(
                    content=ft.Text(name[0].upper(), size=16, weight=ft.FontWeight.W_600),
                    bgcolor=COLORS["accent"] if is_active else COLORS["bg_surface"],
                    radius=21,
                ),
                ft.Container(
                    width=12, height=12, bgcolor=dot_color, border_radius=6,
                    border=ft.border.all(2, COLORS["bg_sidebar"]),
                    right=0, bottom=0,
                ),
            ],
            width=42, height=42,
        )

        badge = None
        if unread > 0:
            badge = ft.Container(
                content=ft.Text(str(unread), size=11,
                                weight=ft.FontWeight.BOLD, color="#ffffff"),
                bgcolor=COLORS["accent"], border_radius=10,
                width=20, height=20, alignment=ft.Alignment.CENTER,
            )

        # Transport icon
        t_icon = None
        if transport:
            icon_name = TRANSPORT_ICONS.get(transport.lower().split()[0])
            if icon_name:
                t_icon = ft.Icon(icon_name, size=12, color=COLORS["text_muted"])

        time_row = [text(ts, "tiny", color=COLORS["text_muted"])]
        if t_icon:
            time_row.insert(0, t_icon)

        info = ft.Column(
            controls=[
                ft.Row(controls=[
                    text(name, "h2"),
                    ft.Container(expand=True),
                    *time_row,
                ]),
                ft.Row(controls=[
                    ft.Container(
                        content=text(preview, "caption", color=COLORS["text_secondary"],
                                     max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        expand=True,
                    ),
                    badge or ft.Container(width=0),
                ]),
            ], spacing=2, expand=True,
        )

        super().__init__(
            content=ft.Row(controls=[avatar, info], spacing=12),
            padding=ft.padding.symmetric(horizontal=12, vertical=8),
            bgcolor=COLORS["bg_active"] if is_active else None,
            border=ft.border.only(
                left=ft.BorderSide(3, COLORS["accent"])) if is_active else None,
            border_radius=0, animate=ANIM_HOVER,
            on_hover=self._hover,
            on_click=lambda e: on_click(chat_data) if on_click else None,
        )

    def _hover(self, e):
        if not self.border:
            self.bgcolor = COLORS["bg_hover"] if e.data == "true" else None
            self.update()


class Sidebar(ft.Container):
    def __init__(self, chats, active_chat_id=None, on_chat_select=None,
                 on_new_chat=None, on_search=None, my_name="User",
                 mesh_status=None):
        self.chats = chats
        self.active_chat_id = active_chat_id
        self._on_chat_select = on_chat_select
        self._on_new_chat = on_new_chat
        self._on_search = on_search
        self._active_tab = "all"

        # Mesh status indicators
        wifi_on = (mesh_status or {}).get("wifi", False)
        ble_on = (mesh_status or {}).get("ble", False)

        mesh_dots = ft.Row(controls=[
            ft.Container(width=8, height=8, border_radius=4,
                         bgcolor=COLORS["online"] if wifi_on else COLORS["offline"],
                         tooltip="WiFi"),
            ft.Container(width=8, height=8, border_radius=4,
                         bgcolor=COLORS["online"] if ble_on else COLORS["offline"],
                         tooltip="BLE"),
        ], spacing=4)

        header = ft.Container(
            content=ft.Row(controls=[
                ft.Row(controls=[
                    ft.Text("🅱", size=20),
                    ft.Column(controls=[
                        text("BridNet", "app_title", color=COLORS["accent"]),
                        ft.Row(controls=[
                            text("Mesh Messenger", "tiny", color=COLORS["text_muted"]),
                            mesh_dots,
                        ], spacing=8),
                    ], spacing=0),
                ], spacing=8),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.SETTINGS_OUTLINED, icon_size=20,
                              icon_color=COLORS["text_secondary"], tooltip="Настройки"),
                ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_size=20,
                              icon_color=COLORS["text_secondary"], tooltip="Новый чат",
                              on_click=lambda e: on_new_chat() if on_new_chat else None),
            ]),
            padding=ft.padding.only(left=16, right=8, top=12, bottom=8),
        )

        tabs = ft.Container(
            content=ft.Row(controls=[
                self._tab("Все", "all"),
                self._tab("Группы", "groups"),
                self._tab("Каналы", "channels"),
                self._tab("🤖", "bots"),
            ], spacing=6),
            padding=ft.padding.symmetric(horizontal=12, vertical=4),
        )

        self._search_field = ft.TextField(
            hint_text="Поиск чатов...",
            hint_style=ft.TextStyle(size=13, color=COLORS["text_muted"]),
            text_size=13, color=COLORS["text_primary"],
            bgcolor=COLORS["bg_surface"], border_radius=12,
            border_color="transparent", focused_border_color=COLORS["accent"],
            height=36, content_padding=ft.padding.symmetric(horizontal=12),
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._on_search_change,
        )
        search = ft.Container(
            content=self._search_field,
            padding=ft.padding.symmetric(horizontal=12, vertical=4),
        )

        self._chat_list = ft.ListView(spacing=0, expand=True)
        self._rebuild_list()

        footer = ft.Container(
            content=ft.Row(controls=[
                ft.CircleAvatar(
                    content=ft.Text(my_name[0].upper(), size=14),
                    bgcolor=COLORS["accent"], radius=16),
                text(my_name, "h2"),
                ft.Container(width=10, height=10,
                             bgcolor=COLORS["online"], border_radius=5),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.SETTINGS, icon_size=18,
                              icon_color=COLORS["text_muted"]),
            ], spacing=8),
            padding=ft.padding.symmetric(horizontal=12, vertical=8),
            border=ft.border.only(top=ft.BorderSide(1, COLORS["divider"])),
        )

        super().__init__(
            content=ft.Column(
                controls=[header, tabs, search, self._chat_list, footer],
                spacing=0,
            ),
            width=320, bgcolor=COLORS["bg_sidebar"],
            border=ft.border.only(right=ft.BorderSide(1, COLORS["divider"])),
        )

    def _tab(self, label, key):
        active = self._active_tab == key
        return ft.Container(
            content=ft.Text(label, size=13, weight=ft.FontWeight.W_500,
                            color="#ffffff" if active else COLORS["text_muted"]),
            bgcolor=COLORS["accent"] if active else "transparent",
            border_radius=16,
            padding=ft.padding.symmetric(horizontal=12, vertical=4),
            on_click=lambda e, k=key: self._set_tab(k),
            animate=ANIM_HOVER,
        )

    def _set_tab(self, key):
        self._active_tab = key
        self._rebuild_list()
        self.update()

    def _on_search_change(self, e):
        if self._on_search:
            self._on_search(e.data)
        self._rebuild_list(filter_text=e.data)
        self.update()

    def _rebuild_list(self, filter_text=""):
        self._chat_list.controls.clear()
        for chat in self.chats:
            # Tab filter
            ctype = chat.get("chat_type") or chat.get("chattype") or "private"
            if self._active_tab == "groups" and ctype != "group":
                continue
            if self._active_tab == "channels" and ctype != "channel":
                continue
            if self._active_tab == "bots" and ctype != "bot":
                continue

            # Search filter
            if filter_text:
                name = (chat.get("title") or chat.get("name") or "").lower()
                if filter_text.lower() not in name:
                    continue

            is_active = chat.get("id") == self.active_chat_id
            item = ChatItem(chat, is_active=is_active,
                            on_click=self._on_chat_select)
            self._chat_list.controls.append(item)
            self._chat_list.controls.append(
                ft.Container(height=1, bgcolor=COLORS["divider"]))

    def set_active(self, chat_id):
        self.active_chat_id = chat_id
        self._rebuild_list()
        self.update()

    def refresh(self, chats, mesh_status=None):
        self.chats = chats
        self._rebuild_list()
        self.update()
