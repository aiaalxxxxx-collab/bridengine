"""gui/screens/mesh_dashboard.py — Mesh Dashboard"""
import flet as ft

def show_mesh_dashboard(app, e=None):
    C=app.C; t1=C.get("text","f0f0f5"); t2=C.get("text2","8888a8"); accent=C.get("primary","7c5ce7"); bg=C.get("surface2","1e1e34")
    stats = app.bridge.mesh_stats() if hasattr(app,"bridge") else {}
    peers = app.bridge.mesh_peers() if hasattr(app,"bridge") and hasattr(app.bridge,"mesh_peers") else []
    def sc(icon,label,val):
        return ft.Container(ft.Column([ft.Icon(icon,color=accent,size=24),
            ft.Text(str(val),size=20,weight=ft.FontWeight.BOLD,color=t1),
            ft.Text(label,size=10,color=t2)],horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=2),
            width=100,height=90,border_radius=12,bgcolor=bg,alignment=ft.Alignment.CENTER)
    cards = ft.Row([sc(ft.Icons.CELL_TOWER,"Peers",stats.get("active_peers",len(peers))),
        sc(ft.Icons.UPLOAD,"TX",stats.get("tx",0)), sc(ft.Icons.DOWNLOAD,"RX",stats.get("rx",0)),
        sc(ft.Icons.SPEED,"RTT",f"{stats.get('rtt_ms',0)}ms")],spacing=8,alignment=ft.MainAxisAlignment.CENTER)
    def pill(name,active):
        return ft.Container(ft.Text(name,size=10,weight=ft.FontWeight.BOLD,color="white" if active else "#555"),
            bgcolor=accent if active else "transparent",border_radius=12,padding=ft.padding.symmetric(4,10),
            border=ft.border.all(1,accent if active else "#333"))
    tp = ft.Row([pill(n,stats.get(f"{n.lower()}_active",False)) for n in ["BLE","WiFi","TCP","LoRa","Tor"]],spacing=6)
    pl = ft.Column(spacing=4,tight=True)
    for p in peers[:20]:
        pid = p.get("id",b"").hex()[:8] if isinstance(p,dict) else str(p)[:8]
        pl.controls.append(ft.ListTile(leading=ft.Icon(ft.Icons.DEVICES,color=t2,size=18),title=ft.Text(pid,size=12,color=t1)))
    dlg = ft.AlertDialog(
        title=ft.Row([ft.Icon(ft.Icons.CELL_TOWER,color=accent),ft.Text("Mesh",size=16,weight=ft.FontWeight.BOLD,color=t1)],spacing=8),
        content=ft.Container(ft.Column([cards,ft.Container(height=4),tp,ft.Divider(),
            ft.Text("Peers",size=12,weight=ft.FontWeight.BOLD,color=t2),pl],spacing=8,scroll=ft.ScrollMode.AUTO,tight=True),width=420,height=400),
        actions=[ft.TextButton("Close",on_click=lambda e:(setattr(dlg,"open",False),app.page.update()))],
        bgcolor=C.get("bg","0d0d15"),shape=ft.RoundedRectangleBorder(radius=16))
    app.page.overlay.clear(); app.page.overlay.append(dlg); dlg.open=True; app.page.update()
