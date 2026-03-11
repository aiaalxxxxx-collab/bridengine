"""gui/screens/media_panel.py — Media Viewer & Gallery"""
import flet as ft, os

def show_media_viewer(app, filepath):
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".png",".jpg",".jpeg",".webp",".gif"):
        content = ft.Image(src=filepath, fit=ft.ImageFit.CONTAIN, expand=True)
    elif ext in (".mp4",".webm"):
        content = ft.Column([ft.Icon(ft.Icons.PLAY_CIRCLE,size=64,color="white"),
            ft.Text(os.path.basename(filepath),color="white")],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER)
    else:
        content = ft.Column([ft.Icon(ft.Icons.INSERT_DRIVE_FILE,size=48),
            ft.Text(os.path.basename(filepath),size=14),
            ft.Text(f"{os.path.getsize(filepath)//1024} KB",size=11)],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    dlg = ft.AlertDialog(content=ft.Container(content,width=600,height=450,bgcolor="black",
        alignment=ft.Alignment.CENTER,border_radius=12),
        actions=[ft.TextButton("Close",on_click=lambda e:(setattr(dlg,"open",False),app.page.update()))],
        bgcolor="#0d0d15",shape=ft.RoundedRectangleBorder(radius=16))
    app.page.overlay.clear(); app.page.overlay.append(dlg); dlg.open=True; app.page.update()
