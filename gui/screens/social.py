"""gui/screens/social.py — Stories, Channels, Communities"""
import flet as ft
from time import time

def show_stories(app, e=None):
    C=app.C; t1=C.get("text","f0f0f5"); t2=C.get("text2","8888a8"); accent=C.get("primary","7c5ce7")
    stories = app.bridge.get_stories() if hasattr(app,"bridge") and hasattr(app.bridge,"get_stories") else []
    items = []
    for s in stories:
        items.append(ft.Container(ft.Column([ft.Text(s.get("text",""),size=14,color=t1),
            ft.Text(f"{int(time()-s.get('ts',0))}s ago",size=10,color=t2)],spacing=2,tight=True),
            padding=12,border_radius=10,bgcolor=C.get("surface2","1e1e34")))
    if not items: items.append(ft.Text("No stories yet",size=13,color=t2))
    tf = ft.TextField(hint_text="What's on your mind?",expand=True,border_radius=12)
    def post(ev):
        if tf.value:
            app.bridge.post_story(tf.value) if hasattr(app,"bridge") else None
            app.snack("Story posted!"); dlg.open=False; app.page.update()
    dlg = ft.AlertDialog(title=ft.Text("Stories",size=16,weight=ft.FontWeight.BOLD,color=t1),
        content=ft.Container(ft.Column(items+[ft.Divider(),ft.Row([tf,ft.IconButton(ft.Icons.SEND,on_click=post,icon_color=accent)])],
            spacing=8,scroll=ft.ScrollMode.AUTO,tight=True),width=380,height=400),
        actions=[ft.TextButton("Close",on_click=lambda e:(setattr(dlg,"open",False),app.page.update()))],
        bgcolor=C.get("bg","0d0d15"))
    app.page.overlay.clear(); app.page.overlay.append(dlg); dlg.open=True; app.page.update()
