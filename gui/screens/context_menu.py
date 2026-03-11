"""gui/screens/context_menu.py — Message Context Menu"""
import flet as ft

def show_message_menu(app, mid, text, is_outgoing):
    items = []
    emojis = ["\U0001f44d","\u2764\ufe0f","\U0001f602","\U0001f62e","\U0001f622","\U0001f525"]
    react_row = ft.Row([ft.TextButton(em, on_click=lambda e,em=em: _react(app,mid,em,dlg)) for em in emojis], spacing=4)
    items.append(ft.Container(react_row, padding=8))
    items.append(ft.ListTile(leading=ft.Icon(ft.Icons.REPLY), title=ft.Text("Reply"),
        on_click=lambda e: (setattr(app,"replyto",mid), _close(app,dlg))))
    items.append(ft.ListTile(leading=ft.Icon(ft.Icons.FORWARD), title=ft.Text("Forward"),
        on_click=lambda e: _close(app,dlg)))
    items.append(ft.ListTile(leading=ft.Icon(ft.Icons.COPY), title=ft.Text("Copy"),
        on_click=lambda e: (_copy(app,text), _close(app,dlg))))
    if is_outgoing:
        items.append(ft.ListTile(leading=ft.Icon(ft.Icons.EDIT), title=ft.Text("Edit"),
            on_click=lambda e: _edit(app,mid,text,dlg)))
        items.append(ft.ListTile(leading=ft.Icon(ft.Icons.DELETE,color="red"), title=ft.Text("Delete"),
            on_click=lambda e: _delete(app,mid,dlg)))
    items.append(ft.ListTile(leading=ft.Icon(ft.Icons.PUSH_PIN), title=ft.Text("Pin"),
        on_click=lambda e: _close(app,dlg)))
    dlg = ft.BottomSheet(content=ft.Container(ft.Column(items,tight=True,scroll=ft.ScrollMode.AUTO),padding=10),open=True)
    app.page.overlay.clear(); app.page.overlay.append(dlg); app.page.update()

def _close(app,dlg): dlg.open=False; app.page.overlay.clear(); app.page.update()
def _copy(app,text): app.page.set_clipboard(text); app.snack("Copied")
def _react(app,mid,emoji,dlg):
    _close(app,dlg)
    if app.peerid: app.runt(app.bridge.react(app.peerid,mid,emoji) if hasattr(app,"bridge") else app.net.sendreact(app.peerid,mid,emoji))
    app.reloadchat()
def _edit(app,mid,text,dlg):
    _close(app,dlg); app.wmsgfield.value=text; setattr(app,"_editing_mid",mid); app.page.update()
def _delete(app,mid,dlg):
    _close(app,dlg)
    if hasattr(app,"bridge"): app.runt(app.bridge.delete_msg(mid))
    app.reloadchat()
