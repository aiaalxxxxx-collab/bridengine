"""gui/screens/settings.py — Settings Screen"""
import flet as ft

def show_settings(app, e=None):
    C=app.C; t1=C.get("text","f0f0f5"); t2=C.get("text2","8888a8"); accent=C.get("primary","7c5ce7"); bgs=C.get("surface2","1e1e34")
    def _sec(title, items):
        return ft.Container(ft.Column([ft.Text(title,size=11,weight=ft.FontWeight.BOLD,color=t2)]+items,spacing=4,tight=True),padding=12,border_radius=10,bgcolor=bgs)
    def _it(icon, label, oc=None):
        return ft.ListTile(leading=ft.Icon(icon,color=t2,size=20),title=ft.Text(label,size=13,color=t1),on_click=oc,content_padding=ft.padding.symmetric(0,4))

    fs = ft.Slider(min=10,max=24,value=app.fontsize,divisions=14,width=200,
        on_change=lambda e: (setattr(app,"fontsize",int(e.control.value)), app.db.set_setting("fontsize",str(int(e.control.value)))))

    sections = [
        _sec("Account", [_it(ft.Icons.PERSON,"Profile"), _it(ft.Icons.KEY,"Change Password")]),
        _sec("Privacy", [_it(ft.Icons.LOCK,"PIN Lock"), _it(ft.Icons.SECURITY,"2FA (TOTP)"), _it(ft.Icons.DEVICES,"Sessions")]),
        _sec("Chat", [ft.Row([ft.Icon(ft.Icons.FORMAT_SIZE,color=t2),ft.Text("Font",color=t1),fs],spacing=8),
            _it(ft.Icons.WALLPAPER,"Wallpaper"), _it(ft.Icons.BACKUP,"Backups")]),
        _sec("Mesh", [_it(ft.Icons.CELL_TOWER,"Dashboard"), _it(ft.Icons.BLUETOOTH,"BLE"), _it(ft.Icons.WIFI,"WiFi Direct")]),
        _sec("About", [_it(ft.Icons.INFO,"BridNet v1.0"),
            _it(ft.Icons.WORKSPACE_PREMIUM,"Premium",oc=lambda e: app.showpremiumpage(e) if hasattr(app,"showpremiumpage") else None)]),
    ]
    dlg = ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.SETTINGS,color=accent),ft.Text("Settings",size=18,weight=ft.FontWeight.BOLD,color=t1)],spacing=8),
        content=ft.Container(ft.Column(sections,spacing=12,scroll=ft.ScrollMode.AUTO,tight=True),width=420,height=500),
        actions=[ft.TextButton("Close",on_click=lambda e:(setattr(dlg,"open",False),app.page.update()))],
        bgcolor=C.get("bg","0d0d15"),shape=ft.RoundedRectangleBorder(radius=16))
    app.page.overlay.clear(); app.page.overlay.append(dlg); dlg.open=True; app.page.update()
