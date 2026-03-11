"""gui/screens/voice_ui.py — Voice Recording & Playback UI"""
import flet as ft, time as _time

class VoiceUI:
    def __init__(self, app):
        self.app = app; self.recording = False; self.start_time = 0

    def toggle_record(self, e=None):
        if self.recording: self.stop_record()
        else: self.start_record()

    def start_record(self):
        self.recording = True; self.start_time = _time.time(); self.app.snack("\U0001f3a4 Recording...")

    def stop_record(self):
        self.recording = False; d = _time.time()-self.start_time; self.app.snack(f"\U0001f3a4 {d:.1f}s recorded")

    def build_waveform(self, amps, color="#7c5ce7", w=200, h=40):
        mx = max(amps) if amps else 1
        bars = [ft.Container(width=3,height=max(2,int((a/mx)*h)),bgcolor=color,border_radius=2) for a in amps[-30:]]
        return ft.Row(bars,spacing=1,alignment=ft.MainAxisAlignment.CENTER,vertical_alignment=ft.CrossAxisAlignment.END)

    def build_playback(self, dur, on_play=None):
        return ft.Row([ft.IconButton(ft.Icons.PLAY_ARROW,on_click=on_play,icon_color="#7c5ce7"),
            ft.Container(height=3,expand=True,bgcolor="#7c5ce720",border_radius=2),
            ft.Text(f"{int(dur//60)}:{int(dur%60):02d}",size=11)],spacing=8)
