"""BridNet — Chat Area: header, messages, input bar. Real engine hooks."""
import flet as ft
from datetime import datetime
from gui.theme import COLORS, FONTS, ANIM_HOVER, TRANSPORT_ICONS, text


class MessageBubble(ft.Container):
    def __init__(self, msg, is_self=False):
        txt = msg.get("text") or ""
        time_str = msg.get("time") or ""
        status = msg.get("status") or ""
        msg_type = msg.get("msg_type") or msg.get("msgtype") or "text"
        reply_to = msg.get("reply_to") or msg.get("replyto") or ""

        # Status checkmarks
        check = ""
        if is_self:
            check = " ✓✓" if status == "read" else " ✓" if status in ("delivered","sent") else ""

        # Reply preview
        reply_widget = None
        if reply_to:
            reply_widget = ft.Container(
                content=ft.Text(f"↩ {reply_to[:60]}", size=12,
                                color=COLORS["text_secondary"], italic=True),
                bgcolor=COLORS["bubble_reply"],
                border=ft.border.only(left=ft.BorderSide(3, COLORS["accent"])),
                border_radius=8, padding=8,
            )

        # File/voice/image indicators
        content_widget = ft.Text(txt, size=15,
            color=COLORS["bubble_self_text"] if is_self else COLORS["bubble_other_text"])
        if msg_type == "voice":
            content_widget = ft.Row(controls=[
                ft.Icon(ft.Icons.PLAY_ARROW, color=COLORS["accent_light"], size=20),
                ft.Container(height=4, width=120, bgcolor=COLORS["accent_light"],
                             border_radius=2),
                ft.Text(txt or "0:12", size=12, color=COLORS["text_muted"]),
            ], spacing=8)
        elif msg_type == "file":
            content_widget = ft.Row(controls=[
                ft.Icon(ft.Icons.INSERT_DRIVE_FILE, color=COLORS["accent_light"], size=24),
                ft.Text(txt or "file", size=14,
                        color=COLORS["bubble_self_text"] if is_self else COLORS["bubble_other_text"]),
            ], spacing=8)
        elif msg_type == "image":
            content_widget = ft.Column(controls=[
                ft.Container(
                    width=200, height=150, bgcolor=COLORS["bg_surface"],
                    border_radius=8,
                    content=ft.Icon(ft.Icons.IMAGE, size=48, color=COLORS["text_muted"]),
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Text(txt, size=13, color=COLORS["text_muted"]) if txt else ft.Container(),
            ], spacing=4)

        time_row = ft.Row(controls=[
            ft.Container(expand=True),
            ft.Text(f"{time_str}{check}", size=11,
                    color=COLORS["accent_light"] if is_self else COLORS["text_muted"]),
        ], spacing=4)

        bubble_children = []
        if reply_widget:
            bubble_children.append(reply_widget)
        bubble_children.append(content_widget)
        bubble_children.append(time_row)

        bubble = ft.Container(
            content=ft.Column(controls=bubble_children, spacing=4, tight=True),
            bgcolor=COLORS["bubble_self"] if is_self else COLORS["bubble_other"],
            border_radius=ft.border_radius.only(
                top_left=16 if is_self else 4,
                top_right=4 if is_self else 16,
                bottom_left=16, bottom_right=16,
            ),
            padding=ft.padding.only(left=16, right=16, top=10, bottom=8),
            shadow=ft.BoxShadow(
                blur_radius=8, spread_radius=0,
                offset=ft.Offset(0, 2), color="#00000020",
            ),
            width=500,
        )

        super().__init__(
            content=bubble,
            alignment=ft.Alignment.CENTER_RIGHT if is_self else ft.Alignment.CENTER_LEFT,
            padding=ft.padding.only(
                left=80 if is_self else 12,
                right=12 if is_self else 80,
                top=2, bottom=2,
            ),
            animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_IN_OUT),
        )


class ChatHeader(ft.Container):
    def __init__(self, chat, on_back=None, on_call=None, on_video=None, on_search=None):
        name = chat.get("title") or chat.get("name") or "?"
        status = chat.get("status", "offline")
        transport = chat.get("transport", "")

        status_text = {"online": "online", "idle": "idle"}.get(status, "offline")
        if transport:
            status_text += f" · {transport}"

        dot_color = {"online": COLORS["online"], "idle": COLORS["idle"]}.get(
            status, COLORS["offline"])

        # E2E lock icon
        is_encrypted = chat.get("encrypted", True)

        super().__init__(
            content=ft.Row(controls=[
                ft.IconButton(ft.Icons.ARROW_BACK, icon_size=20,
                              icon_color=COLORS["text_secondary"],
                              on_click=lambda e: on_back() if on_back else None,
                              visible=on_back is not None),
                ft.CircleAvatar(
                    content=ft.Text(name[0].upper(), size=14),
                    bgcolor=COLORS["bg_surface"], radius=18),
                ft.Column(controls=[
                    ft.Row(controls=[
                        text(name, "h1"),
                        ft.Icon(ft.Icons.LOCK, size=12,
                                color=COLORS["accent_light"]) if is_encrypted else ft.Container(),
                    ], spacing=4),
                    ft.Row(controls=[
                        ft.Container(width=8, height=8,
                                     bgcolor=dot_color, border_radius=4),
                        text(status_text, "tiny", color=COLORS["text_secondary"]),
                    ], spacing=4),
                ], spacing=0, expand=True),
                ft.IconButton(ft.Icons.SEARCH, icon_size=22,
                              icon_color=COLORS["text_secondary"], tooltip="Поиск",
                              on_click=lambda e: on_search() if on_search else None),
                ft.IconButton(ft.Icons.CALL_OUTLINED, icon_size=22,
                              icon_color=COLORS["text_secondary"], tooltip="Звонок",
                              on_click=lambda e: on_call() if on_call else None),
                ft.IconButton(ft.Icons.VIDEOCAM_OUTLINED, icon_size=22,
                              icon_color=COLORS["text_secondary"], tooltip="Видео",
                              on_click=lambda e: on_video() if on_video else None),
                ft.IconButton(ft.Icons.MORE_VERT, icon_size=22,
                              icon_color=COLORS["text_secondary"], tooltip="Ещё"),
            ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            height=64, bgcolor=COLORS["bg_main"],
            padding=ft.padding.symmetric(horizontal=8),
            border=ft.border.only(bottom=ft.BorderSide(1, "#ffffff08")),
        )


class InputBar(ft.Container):
    def __init__(self, on_send=None, on_attach=None, on_voice=None):
        self._on_send = on_send
        self._on_attach = on_attach

        self._field = ft.TextField(
            hint_text="Сообщение...",
            hint_style=ft.TextStyle(size=15, color=COLORS["text_muted"]),
            text_size=15, color=COLORS["text_primary"],
            bgcolor=COLORS["bg_surface"], border_radius=24,
            border_color="transparent", focused_border_color=COLORS["accent"],
            height=44, expand=True,
            content_padding=ft.padding.symmetric(horizontal=20),
            on_submit=self._send, on_change=self._on_change,
        )

        self._send_btn = ft.Container(
            content=ft.Icon(ft.Icons.MIC, color="#ffffff", size=20),
            width=40, height=40, bgcolor=COLORS["accent"], border_radius=20,
            alignment=ft.Alignment.CENTER, on_click=self._send,
            shadow=ft.BoxShadow(blur_radius=20, spread_radius=4,
                                color=COLORS["accent_glow"]),
            animate_scale=ft.Animation(100, ft.AnimationCurve.BOUNCE_OUT),
        )

        # Reply bar (hidden by default)
        self._reply_bar = ft.Container(
            content=ft.Row(controls=[
                ft.Container(width=3, height=30, bgcolor=COLORS["accent"]),
                ft.Column(controls=[
                    ft.Text("", size=12, weight=ft.FontWeight.W_600,
                            color=COLORS["accent"]),
                    ft.Text("", size=12, color=COLORS["text_secondary"],
                            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ], spacing=0, expand=True),
                ft.IconButton(ft.Icons.CLOSE, icon_size=16,
                              icon_color=COLORS["text_muted"],
                              on_click=self._cancel_reply),
            ], spacing=8),
            visible=False,
            padding=ft.padding.symmetric(horizontal=12, vertical=4),
            bgcolor=COLORS["bg_surface"],
        )
        self._reply_to = None

        super().__init__(
            content=ft.Column(controls=[
                self._reply_bar,
                ft.Row(controls=[
                    ft.IconButton(ft.Icons.MENU, icon_size=24,
                                  icon_color=COLORS["text_secondary"]),
                    self._field,
                    ft.IconButton(ft.Icons.ATTACH_FILE, icon_size=24,
                                  icon_color=COLORS["text_secondary"],
                                  tooltip="Файл",
                                  on_click=lambda e: on_attach() if on_attach else None),
                    self._send_btn,
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ], spacing=0),
            bgcolor=COLORS["bg_main"],
            padding=ft.padding.only(left=8, right=8, bottom=4),
            border=ft.border.only(top=ft.BorderSide(1, "#ffffff08")),
        )

    def set_reply(self, name, preview):
        self._reply_bar.content.controls[1].controls[0].value = name
        self._reply_bar.content.controls[1].controls[1].value = preview
        self._reply_bar.visible = True
        self._reply_to = preview
        self._reply_bar.update()

    def _cancel_reply(self, e):
        self._reply_bar.visible = False
        self._reply_to = None
        self._reply_bar.update()

    def _on_change(self, e):
        has_text = bool(self._field.value and self._field.value.strip())
        icon = ft.Icons.SEND if has_text else ft.Icons.MIC
        self._send_btn.content = ft.Icon(icon, color="#ffffff", size=20)
        self._send_btn.update()

    def _send(self, e):
        val = self._field.value
        if val and val.strip() and self._on_send:
            self._on_send(val.strip(), self._reply_to)
            self._field.value = ""
            self._field.update()
            self._cancel_reply(None)
            self._on_change(None)


class EmptyChat(ft.Container):
    def __init__(self, on_new_chat=None):
        super().__init__(
            content=ft.Column(controls=[
                ft.Text("🅱", size=64),
                text("BridNet", "app_title", color=COLORS["accent"]),
                text("Mesh Messenger", "caption", color=COLORS["text_muted"]),
                ft.Container(height=16),
                text("Выберите чат или начните новый", "body",
                     color=COLORS["text_secondary"]),
                ft.Container(height=24),
                ft.ElevatedButton("✨ Новый чат", bgcolor=COLORS["bg_surface"],
                                  color=COLORS["text_primary"],
                                  on_click=lambda e: on_new_chat() if on_new_chat else None),
                ft.ElevatedButton("👥 Создать группу", bgcolor=COLORS["bg_surface"],
                                  color=COLORS["text_primary"]),
                ft.ElevatedButton("📢 Создать канал", bgcolor=COLORS["bg_surface"],
                                  color=COLORS["text_primary"]),
                ft.Container(height=24),
                text("🔒 E2E encrypted · 📡 Mesh ready", "tiny",
                     color=COLORS["text_muted"]),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
            expand=True, alignment=ft.Alignment.CENTER,
        )


class OfflineBanner(ft.Container):
    """Shows pending DTN messages count."""
    def __init__(self, count=0):
        super().__init__(
            content=ft.Row(controls=[
                ft.Icon(ft.Icons.CLOUD_QUEUE, size=16, color=COLORS["idle"]),
                ft.Text(f"{count} сообщений ожидают доставки (DTN)",
                        size=12, color=COLORS["idle"]),
            ], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
            bgcolor="#ffa50215", height=28 if count > 0 else 0,
            padding=ft.padding.symmetric(horizontal=12),
            visible=count > 0,
        )


class ChatArea(ft.Column):
    def __init__(self, chat=None, messages=None, my_id="me",
                 on_send=None, on_back=None, on_attach=None,
                 pending_count=0):
        self.chat = chat
        self._my_id = my_id
        self._on_send = on_send

        if not chat:
            super().__init__(controls=[EmptyChat()], expand=True)
            return

        self._msg_list = ft.ListView(spacing=4, expand=True, auto_scroll=True)
        for msg in (messages or []):
            is_self = msg.get("sender") == my_id or msg.get("sender_id") == my_id
            self._msg_list.controls.append(MessageBubble(msg, is_self=is_self))

        self._input = InputBar(on_send=self._handle_send, on_attach=on_attach)

        super().__init__(controls=[
            ChatHeader(chat, on_back=on_back),
            OfflineBanner(count=pending_count),
            self._msg_list,
            self._input,
        ], expand=True, spacing=0)

    def _handle_send(self, text_val, reply_to=None):
        msg = {
            "text": text_val, "sender": self._my_id,
            "time": datetime.now().strftime("%H:%M"), "status": "sent",
            "reply_to": reply_to or "",
        }
        self._msg_list.controls.append(MessageBubble(msg, is_self=True))
        self._msg_list.update()
        if self._on_send:
            self._on_send(self.chat, text_val, reply_to)

    def add_message(self, msg):
        is_self = msg.get("sender") == self._my_id
        self._msg_list.controls.append(MessageBubble(msg, is_self=is_self))
        self._msg_list.update()

    def update_status(self, msg_id, status):
        pass  # TODO: find bubble by msg_id, update checkmarks
