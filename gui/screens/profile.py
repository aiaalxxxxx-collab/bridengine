"""gui/screens/profile.py — Profile / Peer Info"""
import flet as ft

def show_profile(app, peer_id=None, is_group=False):
    C=app.C; t1=C.get("text","f0f0f5"); t2=C.get("text2","8888a8"); accent=C.get("primary","7c5ce7")
    if is_group and peer_id:
        g = app.db.group(peer_id); name = g[1] if g else "?"
        members = app.db.group_members(peer_id); sub = f"{len(members)} members"; letter = name[0].upper()
    else:
        p = app.db.peer(peer_id) if peer_id else None
        name = p[2] if p and p[2] else (peer_id.hex()[:8] if peer_id else "?")
        letter = name[0].upper(); sub = ""; members = []
    header = ft.Column([ft.CircleAvatar(content=ft.Text(letter,size=24),radius=36,bgcolor=accent),
        ft.Text(name,size=20,weight=ft.FontWeight.BOLD,color=t1), ft.Text(sub,size=12,color=t2)],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=4)
    acts = ft.Row([ft.IconButton(ft.Icons.CALL,icon_color=accent),ft.IconButton(ft.Icons.VIDEOCAM,icon_color=accent),
        ft.IconButton(ft.Icons.SEARCH,icon_color=accent)],alignment=ft.MainAxisAlignment.CENTER,spacing=16)
    items = [header,ft.Container(height=8),acts,ft.Divider()]
    if members:
        items.append(ft.Text("Members",size=12,weight=ft.FontWeight.BOLD,color=t2))
        for uid in members[:20]:
            p2 = app.db.peer(uid); n2 = p2[2] if p2 and p2[2] else uid.hex()[:8]
            items.append(ft.ListTile(leading=ft.CircleAvatar(content=ft.Text(n2[0].upper(),size=12),radius=16,bgcolor=accent),
                title=ft.Text(n2,size=13,color=t1)))
    dlg = ft.AlertDialog(content=ft.Container(ft.Column(items,spacing=8,scroll=ft.ScrollMode.AUTO,tight=True),width=380,height=450),
        actions=[ft.TextButton("Close",on_click=lambda e:(setattr(dlg,"open",False),app.page.update()))],
        bgcolor=C.get("bg","0d0d15"),shape=ft.RoundedRectangleBorder(radius=16))
    app.page.overlay.clear(); app.page.overlay.append(dlg); dlg.open=True; app.page.update()
