from gui._shim import *
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

# from gui_patch import apply_botfather_patch  # REMOVED: moved to _trash
# from urui_patch import apply_urui_patch  # CLEANUP: removed
# from db_patch import patch_db  # CLEANUP: removed
# === VOICE ===
import threading, wave, io, struct as _struct, time as _time
try:
    from common.voice import VoiceEngine, CallState
    HAS_VOICE = True
except: HAS_VOICE = False
try:
    import pyaudio as _pa
    HAS_PYAUDIO = True
except: HAS_PYAUDIO = False


import flet as ft
import asyncio, re, tempfile
from time import time
from datetime import datetime
from os import path, urandom


THEMES = {
    'dark':     {"bg":"#0d0d15","surface":"#12121e","surface2":"#1e1e34","primary":"#7c5ce7",
                 "text":"#f0f0f5","text2":"#8888a8","self":"#7c5ce7","other":"#1e1e34","err":"#FF6B6B","ok":"#51CF66","hover":"#262645","active":"#2c2c50","muted":"#555570","accent_light":"#a29bfe","glow":"#7c5ce730","bubble_self_text":"#ffffff","bubble_other_text":"#f0f0f5","bg_deep":"#0d0d15","bg_sidebar":"#12121e","bg_main":"#16162a","accent_dark":"#5a45b5","bubble_reply":"#262645","online":"#2ed573","idle":"#ffa502","offline":"#555570"},
    'midnight': {"bg":"#0B1120","surface":"#111827","surface2":"#1F2937","primary":"#818CF8",
                 "text":"#F1F5F9","text2":"#64748B","self":"#1E3A5F","other":"#162033","err":"#FB7185","ok":"#34D399","hover":"#1a2744","active":"#243555","muted":"#4a5568","accent_light":"#93a3f8","glow":"#818cf820","bubble_self_text":"#ffffff","bubble_other_text":"#F1F5F9","bg_deep":"#0B1120","bg_sidebar":"#111827","bg_main":"#1a2235","accent_dark":"#6366b0","bubble_reply":"#1a2744","online":"#2ed573","idle":"#ffa502","offline":"#4a5568"},
    'neon':     {"bg":"#0A0A0F","surface":"#12121A","surface2":"#1C1C2E","primary":"#00D4AA",
                 "text":"#E0E0F0","text2":"#555577","self":"#0D2E28","other":"#151520","err":"#FF4757","ok":"#00D4AA","hover":"#1a1a28","active":"#222235","muted":"#444466","accent_light":"#33ffcc","glow":"#00d4aa20","bubble_self_text":"#ffffff","bubble_other_text":"#E0E0F0","bg_deep":"#0A0A0F","bg_sidebar":"#12121A","bg_main":"#161622","accent_dark":"#00a88a","bubble_reply":"#1a1a28","online":"#2ed573","idle":"#ffa502","offline":"#444466"},
    'light':    {"bg":"#F8F9FC","surface":"#FFFFFF","surface2":"#E8ECF2","primary":"#7c5ce7",
                 "text":"#1A1A2E","text2":"#6B7280","self":"#EDE9FF","other":"#F0F2F5","err":"#EF4444","ok":"#10B981","hover":"#E2E5F0","active":"#D5D8E8","muted":"#9CA3AF","accent_light":"#a29bfe","glow":"#7c5ce730","bubble_self_text":"#1A1A2E","bubble_other_text":"#1A1A2E","bg_deep":"#F0F1F6","bg_sidebar":"#FFFFFF","bg_main":"#F0F2F5","accent_dark":"#5a45b5","bubble_reply":"#E2E5F0","online":"#2ed573","idle":"#ffa502","offline":"#9CA3AF"},
}
REACTS = ["❤️","👍","😂","😮","😢","🔥"]
STATUS_COLORS = {0: 'transparent', 1: '#43B581', 2: '#FAA61A', 3: '#F04747', 4: 'transparent'}

FONTS = {"h1": 20, "h2": 16, "body": 15, "caption": 13, "tiny": 11, "badge": 11}
STATUS_LABELS = ['Offline', 'Online', 'Idle', 'Do Not Disturb', 'Invisible']

class App:
    def __init__(s, page: ft.Page):
        s.loop = None
        s.page = page
        s.C = THEMES['dark']
        s.page.title = "BRIDNET"
        s.page.window.width, s.page.window.height = 1100, 750
        s.page.bgcolor = s.C.get("bg_main",s.C["bg"])
        s.page.theme_mode = ft.ThemeMode.DARK
        s.page.bgcolor = s.C.get("bg_main",s.C["bg"])
        s.page.theme = ft.Theme(
            scaffold_bgcolor=s.C['bg'],
            color_scheme=ft.ColorScheme(
                surface=s.C['bg'],
                on_surface=s.C['text'],
                surface_variant=s.C['bg'],
                surface_tint=ft.Colors.TRANSPARENT,
                surface_container=s.C['bg'],
                surface_container_high=s.C['bg'],
                surface_container_low=s.C['bg'],
                surface_container_lowest=s.C['bg'],
                surface_bright=s.C['bg'],
                surface_dim=s.C['bg'],
            ),
            scrollbar_theme=ft.ScrollbarTheme(
                track_color=ft.Colors.TRANSPARENT,
                track_border_color=ft.Colors.TRANSPARENT,
            ),
        )
        s.db = _bridge.db_adapter
        # patch_db(s.db)  # CLEANUP
        s.polls = PollManager(s.db)
        s.premium = BridPremium(s.db)
        s.ai = BridAI(s.premium)
        s.net = _bridge.net_adapter  # CLEANUP: fixed init
        s.net.on_typing = s._on_typing
        s.net.on_react = s.net.on_edit = s.net.on_delete = lambda *a: s._reload_chat()
        s.net.on_file_progress = s._on_file_progress
        s.net.on_file_complete = s._on_file_complete
        s.net.on_call = s._on_call
        s.net.on_call_end = s._on_call_end
        # apply_botfather_patch(s)
        # apply_urui_patch(s)  # CLEANUP
        s.net.on_group_msg = s._on_group_msg
        s.net.on_key_change = s._show_key_change_dialog
        s.net.on_presence = s._on_peer_presence
        s.peer_id = s.group_id = s.reply_to = None
        s.current_folder = None
        s.show_archived = False
        s.in_call = False
        s._call_sec = 0
        s._call_timer = None
        s._call_ring = None
        s._call_muted = False
        s._last_typing = 0
        s.font_size = int(s.db.get_setting('font_size') or 14)
        s.w = {}
        s.loc_mgr = None
        s.page.on_keyboard_event = s._on_hotkey
        s._loop = None

    # ════════════════════════════════════════════════════════════════
    #  HELPERS
    # ════════════════════════════════════════════════════════════════


    def show_premium_page(s, e=None):
        from common.premium import BridPremium, PLANS
        uid = s.db.get_identity('main') or b'\x00' * 8
        s.premium = BridPremium(s.db)
        is_prem = s.premium.is_premium(uid)
        accent = s.C.get('primary', '#7c5ce7')
        bg_s = s.C.get('surface2', '#1e1e34')
        bg_h = s.C.get('surface', '#262645')
        t1 = s.C.get('text', '#f0f0f5')
        t2 = s.C.get('text2', '#8888a8')
        if is_prem:
            banner = ft.Container(ft.Row([ft.Icon(ft.Icons.WORKSPACE_PREMIUM, color='#FFD700', size=28), ft.Column([ft.Text("Premium Active", size=18, weight=ft.FontWeight.BOLD, color='#FFD700'), ft.Text("All features unlocked", size=12, color=t2)], spacing=2, tight=True)], spacing=12), padding=16, border_radius=12, gradient=ft.LinearGradient(begin=ft.alignment.center_left, end=ft.alignment.center_right, colors=['#FFD70015', '#7c5ce715']), border=ft.border.all(1, '#FFD70040'))
        else:
            banner = ft.Container(ft.Row([ft.Icon(ft.Icons.LOCK_OUTLINE, color=t2, size=24), ft.Column([ft.Text("Free Plan", size=16, weight=ft.FontWeight.BOLD, color=t1), ft.Text("Upgrade for full access", size=12, color=t2)], spacing=2, tight=True)], spacing=12), padding=14, border_radius=12, bgcolor=bg_s)
        icons = {'day': '⚡', 'week': '🔥', 'month': '💎', '3month': '🚀', '6month': '👑', 'year': '🌟'}
        pcolors = {'day': '#a29bfe', 'week': '#7c5ce7', 'month': '#6c5ce7', '3month': '#5a45b5', '6month': '#4834a0', 'year': '#FFD700'}
        def _sel(e, n, p, c, b):
            is_white = e.control.border and e.control.border.top.color == '#ffffff'
            if is_white:
                e.control.border = ft.border.all(2, '#FFD70060' if b else c + '40')
            else:
                for card in cards:
                    if hasattr(card, 'border'):
                        pass
                e.control.border = ft.border.all(2, '#ffffff')
                s.snack(chr(11088) + ' ' + n.capitalize() + ' ' + chr(8212) + ' ' + str(p) + ' ' + chr(8381))
            e.control.update()
        def mk(nm, inf):
            best = nm.lower() == 'year'
            cc = pcolors.get(nm.lower(), accent)
            ic = icons.get(nm.lower(), '⭐')
            pr = inf.get('price', 0)
            dd = inf.get('desc', '')
            top_row = []
            if best:
                top_row.append(ft.Container(ft.Text("BEST", size=9, weight=ft.FontWeight.BOLD, color='#0d0d15'), bgcolor='#FFD700', border_radius=4, padding=ft.padding.only(left=6, right=6, top=2, bottom=2)))
            top_row.append(ft.Text(ic + ' ' + nm.capitalize(), size=13, weight=ft.FontWeight.BOLD, color=t1))
            cols = [ft.Row(top_row, spacing=6)]
            if dd:
                cols.append(ft.Text(dd, size=10, color=t2, max_lines=2))
            cols.append(ft.Container(height=4))
            cols.append(ft.Text(str(pr) + " ₽", size=20, weight=ft.FontWeight.BOLD, color=cc))
            return ft.Container(ft.Column(cols, spacing=4, tight=True), padding=14, border_radius=12, bgcolor=bg_s, border=ft.border.all(2, '#FFD70060' if best else cc + '40'), shadow=ft.BoxShadow(blur_radius=16, spread_radius=2, color='#FFD70020') if best else None, width=150, height=110, on_click=lambda e, n=nm, p=inf.get('price',0), c=cc, b=best: _sel(e, n, p, c, b))
        cards = [mk(n, i) for n, i in PLANS.items()]
        free_f = ['1-on-1 chat', 'Basic E2E encryption', 'BLE + WiFi mesh']
        prem_f = ['AI Summary', 'Smart Reply', 'Priority relay', 'Custom themes', 'Voice transcription', 'Unlimited storage']
        def fr(tx, ip=False):
            return ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE if not ip else ft.Icons.WORKSPACE_PREMIUM, size=16, color='#2ed573' if not ip else accent), ft.Text(tx, size=12, color=t1 if not ip else t2)], spacing=8)
        feat = ft.Container(ft.Column([ft.Text("What you get", size=13, weight=ft.FontWeight.BOLD, color=t1), ft.Container(height=4)] + [fr(f) for f in free_f] + [ft.Divider(height=1, color=bg_h), ft.Text("⭐ Premium", size=12, weight=ft.FontWeight.BOLD, color=accent)] + [fr(f, True) for f in prem_f], spacing=6, tight=True), padding=14, border_radius=12, bgcolor=bg_s)
        kf = ft.TextField(label="Activation Key", hint_text="XXXX-XXXX-XXXX-XXXX", width=380, border_radius=10, border_color=accent + '40', focused_border_color=accent, text_size=14, label_style=ft.TextStyle(size=12, color=t2), cursor_color=accent)
        def act(ev):
            if kf.value:
                ok = s.premium.activate_key(uid, kf.value.strip())
                if ok:
                    s.snack("⭐ Premium activated!")
                    dlg.open = False; s.page.overlay.clear()
                else:
                    s.snack("Invalid key", True)
                s.page.update()
        abtn = ft.Container(ft.Row([ft.Icon(ft.Icons.WORKSPACE_PREMIUM, color='#ffffff', size=18), ft.Text("Activate", size=14, weight=ft.FontWeight.BOLD, color='#ffffff')], spacing=8, alignment=ft.MainAxisAlignment.CENTER), padding=ft.padding.symmetric(horizontal=24, vertical=10), border_radius=10, gradient=ft.LinearGradient(begin=ft.alignment.center_left, end=ft.alignment.center_right, colors=[accent, '#a29bfe']), shadow=ft.BoxShadow(blur_radius=12, spread_radius=1, color=accent + '30'), on_click=act, ink=True)
        dlg = ft.AlertDialog(title=ft.Row([ft.Icon(ft.Icons.WORKSPACE_PREMIUM, color=accent, size=24), ft.Text("BridNet Premium", size=18, weight=ft.FontWeight.BOLD, color=t1)], spacing=8), content=ft.Container(ft.Column([banner, ft.Container(height=4), ft.Text("Choose your plan", size=13, weight=ft.FontWeight.BOLD, color=t1), ft.Row(cards, wrap=True, spacing=8, run_spacing=8), ft.Container(height=4), feat, ft.Container(height=8), ft.Text("Have a key?", size=13, weight=ft.FontWeight.BOLD, color=t1), kf, abtn], spacing=8, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.START), width=520, height=480), actions=[ft.TextButton("Close", on_click=lambda e: (setattr(dlg, 'open', False), s.page.update()))], bgcolor=s.C.get('bg', '#0d0d15'), shape=ft.RoundedRectangleBorder(radius=16))
        s._dlg(dlg)

    def show_premium_wall(s, feature_name):
        from common.premium import BridPremium
        uid = s.db.get_identity('main') or b'\x00' * 8
        s.premium = BridPremium(s.db)
        if s.premium.is_premium(uid):
            return True
        accent = s.C.get('primary', '#7c5ce7')
        t1 = s.C.get('text', '#f0f0f5')
        t2 = s.C.get('text2', '#8888a8')
        dlg = ft.AlertDialog(title=ft.Row([ft.Icon(ft.Icons.LOCK, color=accent, size=22), ft.Text("Premium Feature", size=16, weight=ft.FontWeight.BOLD, color=t1)], spacing=8), content=ft.Container(ft.Column([ft.Container(ft.Column([ft.Icon(ft.Icons.WORKSPACE_PREMIUM, color='#FFD700', size=48), ft.Text(feature_name, size=16, weight=ft.FontWeight.BOLD, color=t1), ft.Text("This feature requires Premium", size=13, color=t2)], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8), padding=24, border_radius=12, gradient=ft.LinearGradient(begin=ft.alignment.top_center, end=ft.alignment.bottom_center, colors=[accent + '15', '#00000000']), alignment=ft.alignment.center)], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12), width=350, height=200), actions=[ft.TextButton("Later", on_click=lambda e: (setattr(dlg, 'open', False), s.page.update())), ft.Container(ft.Text("⭐ Get Premium", size=13, weight=ft.FontWeight.BOLD, color='#ffffff'), padding=ft.padding.symmetric(horizontal=16, vertical=8), border_radius=8, gradient=ft.LinearGradient(begin=ft.alignment.center_left, end=ft.alignment.center_right, colors=[accent, '#a29bfe']), on_click=lambda e: (setattr(dlg, 'open', False), s.page.update(), s.show_premium_page()))], bgcolor=s.C.get('bg', '#0d0d15'), shape=ft.RoundedRectangleBorder(radius=16))
        s._dlg(dlg)
        return False

    def snack(s, text, err=False):
        sb = ft.SnackBar(ft.Text(text, color=ft.Colors.WHITE),
                         bgcolor=ft.Colors.RED if err else ft.Colors.GREEN)
        s.page.overlay.append(sb)
        sb.open = True
        s.page.update()

    def _dlg(s, dlg):
        s.page.overlay.clear()
        s.page.overlay.append(dlg)
        dlg.open = True
        s.page.update()

    def _snack(s, msg, err=False):
        s.page.overlay.clear()
        sb = ft.SnackBar(ft.Text(msg, color="#FFF"), bgcolor=s.C["err"] if err else s.C["surface2"], open=True)
        s.page.overlay.append(sb)
        s.page.update()

    def _runt(s, coro):
        import inspect, asyncio as _asyncio, threading
        if not inspect.iscoroutine(coro):
            return
        try:
            loop = _asyncio.get_running_loop()
            _asyncio.ensure_future(coro, loop=loop)
        except RuntimeError:
            if getattr(s, "loop", None):
                _asyncio.run_coroutine_threadsafe(coro, s.loop)
            else:
                def _r():
                    _asyncio.run(coro)
                threading.Thread(target=_r, daemon=True).start()

    def _reload_chat(s):
        if s.peer_id: s._load_msgs()
        elif s.group_id: s._load_group_msgs()

    async def _geofence_loop(s):
        while True:
            await asyncio.sleep(30)
            if s.loc_mgr:
                alerts = s.loc_mgr.check_geofences()
                for uid, dist in alerts:
                    p = s.db.peer(uid)
                    name = p[2] if p and p[2] else uid.hex()[:8]
                    s._snack(f"📍 {name} в {dist:.1f} км от вас!")
                s.loc_mgr.cleanup_live()

    def show_safety_number(s, peer_id):
        saved = s.db.load_ratchet(peer_id)
        if not saved:
            s._snack("Нет активной сессии", True); return
        ik_remote = saved[2]
        ik_local = s.net.crypto.ik_pub
        from common.crypto import Crypto
        sn = Crypto.safety_number(ik_local, ik_remote)
        groups = sn.split(' ')
        line1 = '  '.join(groups[:6])
        line2 = '  '.join(groups[6:])
        dlg = ft.AlertDialog(
            title=ft.Text("Номер безопасности"),
            content=ft.Column([
                ft.Text(line1, font_family="monospace", size=18),
                ft.Text(line2, font_family="monospace", size=18),
                ft.Divider(),
                ft.Text("Сравните этот номер с собеседником",
                        size=12, color=ft.Colors.GREY),
            ], tight=True, spacing=10),
            actions=[ft.TextButton("OK",
                on_click=lambda e: (setattr(dlg,'open',False), s.page.update()))],
        )
        s._dlg(dlg)

    def _show_key_change_dialog(s, peer_id):
        row = s.db.peer(peer_id)
        peer_name = row[2] if row and row[2] else peer_id.hex()[:8]

        def _show_kick_dialog(s, gid):
            members = s.db.group_members(gid)
            items = []
            for uid in members:
                if uid == getattr(s.net,'my_id',b''): continue
                p = s.db.peer(uid)
                name = p[2] if p and p[2] else uid.hex()[:8]
                items.append(ft.ListTile(
                    title=ft.Text(name),
                    on_click=lambda e, u=uid: (
                        setattr(dlg,'open',False),
                        s._runt(s.net.kick_member(gid, u)),
                        s._snack(f"Участник удалён"), s.page.update())))
            dlg = ft.BottomSheet(content=ft.Container(
                ft.Column(items, tight=True, scroll=ft.ScrollMode.AUTO),
                padding=10))
            s._dlg(dlg)

        def _accept(e):
            s.net.crypto.approve_key_change(peer_id, s.db)
            dlg.open = False; s.page.overlay.clear(); s.page.update()
            s._runt(s.net.ensure_e2e(peer_id))
        def _reject(e):
            dlg.open = False; s.page.overlay.clear(); s.page.update()
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("⚠️ Ключ изменён"),
            content=ft.Text(
                f"Ключ шифрования {peer_name} изменился.\n"
                "Это может означать переустановку приложения "
                "или атаку MITM.\n\nПринять новый ключ?"),
            actions=[
                ft.TextButton("Отклонить", on_click=_reject),
                ft.ElevatedButton("Принять", on_click=_accept),
            ],
        )
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  BOOTSTRAP
    # ════════════════════════════════════════════════════════════════

    def run(s):
        if not getattr(s, '_unlocked', False) and s.db.get_setting("passcode"):
            if s.db.get_setting("autologin") == 1:
                s._unlocked = True
                s._show_main()
                s._runt(s.net.start_server())
            else:
                s._show_lock()
            return
        if s.db.identity():
            s._show_main()
            s._runt(s.net.start_server())
        else:
            s._show_setup()

    async def async_run(s):
        s._loop = asyncio.get_running_loop()
        if not getattr(s, '_unlocked', False) and s.db.get_setting("passcode"):
            if s.db.get_setting("autologin") == 1:
                s._unlocked = True
                s._show_main()
                s.page.update()
                s._runt(s.net.start_server())
            else:
                s._show_lock()
                s.page.update()
            return
        if s.db.identity():
            s._show_main()
            s.page.update()
            s._runt(s.net.start_server())
        else:
            s._show_setup()
            s.page.update()

    def _show_lock(s):
        pin = ft.TextField(label="PIN", password=True, width=200, max_length=6,
                           autofocus=True, text_align=ft.TextAlign.CENTER, text_size=24)
        def go(e):
            if passcode_verify(pin.value, s.db.get_setting("passcode")):
                s._unlocked = True; s.page.clean(); s.run()
            else:
                s._snack("❌ Неверный PIN", True); pin.value = ""; s.page.update()
        s.page.clean()
        s.page.add(ft.Container(ft.Column([
            ft.Icon(ft.Icons.LOCK, size=64, color=s.C["primary"]),
            ft.Text("BRIDNET", size=32, weight=ft.FontWeight.BOLD, color=s.C["primary"]),
            ft.Container(height=20), pin,
            ft.ElevatedButton("Войти", on_click=go, width=200, bgcolor=s.C["primary"])
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10),
            alignment=ft.alignment.center, expand=True))

    def _show_setup(s):
        name_f = ft.TextField(label="Имя", width=300, autofocus=True)
        user_f = ft.TextField(label="@username (необязательно)", width=300)
        reg_pass = ft.TextField(label="Придумайте пароль", width=300, password=True, can_reveal_password=True)
        reg_pass2 = ft.TextField(label="Повторите пароль", width=300, password=True, can_reveal_password=True)
        login_pass = ft.TextField(label="Пароль", width=300, password=True, can_reveal_password=True)
        err_txt = ft.Text("", color=s.C["err"], size=12)

        async def do_register(e):
            if not name_f.value:
                err_txt.value = "Введите имя"; s.page.update(); return
            if reg_pass.value and reg_pass.value != reg_pass2.value:
                err_txt.value = "Пароли не совпадают"; s.page.update(); return
            s.net._name_override = name_f.value
            if user_f.value and re.match(r'^[a-z0-9_]{5,32}$', user_f.value):
                s.net._uname_override = user_f.value
            if reg_pass.value:
                s.db.set_setting("passcode",passcode_hash(reg_pass.value))
            s.db.set_setting("autologin", "1")
            await s.net.start_server() if hasattr(s.net, "start_server") else None; s.page.clean(); s._show_main()

        async def do_login(e):
            stored = s.db.get_setting("passcode")
            if not stored:
                err_txt.value = "Аккаунт не найден — зарегистрируйтесь"; s.page.update(); return
            if not passcode_verify(login_pass.value, stored):
                err_txt.value = "Неверный пароль"; s.page.update(); return
            s.db.set_setting("autologin", "1")
            s._unlocked = True
            await s.net.start_server() if hasattr(s.net, "start_server") else None; s.page.clean(); s._show_main()

        reg_col = ft.Column([
            ft.Container(height=20),
            name_f, user_f, reg_pass, reg_pass2, err_txt,
            ft.ElevatedButton("Создать аккаунт", on_click=do_register, width=320, bgcolor=s.C["primary"]),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12)

        login_name = ft.TextField(label="Имя или @username", width=300, autofocus=True)
        login_col = ft.Column([
            ft.Container(height=20),
            login_name, login_pass, err_txt,
            ft.ElevatedButton("Войти", on_click=do_login, width=320, bgcolor=s.C["primary"]),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12)

        tabs = ft.Tabs(
            tabs=[
                ft.Tab(text="Войти", content=ft.Container(login_col, padding=20)),
                ft.Tab(text="Регистрация", content=ft.Container(reg_col, padding=20)),
            ],
            selected_index=0, height=450,
            label_color=s.C["primary"], unselected_label_color=s.C["text2"]
        )

        s.page.clean()
        s.page.add(ft.Container(ft.Column([
            ft.Text("BRIDNET", size=40, weight=ft.FontWeight.BOLD, color=s.C["primary"]),
            ft.Text("Безопасный мессенджер", color=s.C["text2"]),
            tabs,
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            alignment=ft.alignment.center, expand=True))


    # ════════════════════════════════════════════════════════════════
    #  MAIN LAYOUT
    # ════════════════════════════════════════════════════════════════

    def _show_main(s):
        s.page.theme_mode = ft.ThemeMode.DARK
        s.page.bgcolor = s.C.get('bg_main', s.C['bg'])
        s.w = {}
        s.w['peer_list'] = ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO, expand=True)
        s.w['chat_col'] = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=4,
                                    auto_scroll=True)
        s.w_empty_state = ft.Container(
            ft.Column([
                ft.Container(
                    ft.Text('B', size=52, weight=ft.FontWeight.W_900, color='#FFFFFF',
                            text_align=ft.TextAlign.CENTER),
                    width=90, height=90, border_radius=24,
                    gradient=ft.LinearGradient(colors=[s.C['primary'], '#7C4DFF'],
                        begin=ft.alignment.top_left, end=ft.alignment.bottom_right),
                    alignment=ft.alignment.center,
                    shadow=ft.BoxShadow(blur_radius=30, spread_radius=2,
                        color=s.C.get('glow',s.C['primary']+'20')),
                ),
                ft.Container(height=8),
                ft.Text('BridNet', size=24, weight=ft.FontWeight.BOLD, color=s.C['text']),
                ft.Text('Mesh Messenger', size=14, color=s.C['text2']),
                ft.Container(height=24),
                ft.Text('Выберите чат или начните новый', size=14, color=s.C['text2']),
                ft.Container(height=16),
                ft.Row([
                    ft.ElevatedButton("💬 Новый чат", on_click=s._add_peer,
                        bgcolor=s.C['primary'], color="#FFFFFF", height=40),
                    ft.OutlinedButton("👥 Группа", on_click=s._create_group, height=40),
                    ft.OutlinedButton("📢 Канал", on_click=s._create_group, height=40),
                ], spacing=12, alignment=ft.MainAxisAlignment.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.Icon(ft.Icons.LOCK, size=14, color=s.C['text2']),
                    ft.Text('E2E encrypted', size=11, color=s.C['text2']),
                    ft.Text('·', size=11, color=s.C['text2']),
                    ft.Icon(ft.Icons.CELL_TOWER, size=14, color=s.C['text2']),
                    ft.Text('Mesh ready', size=11, color=s.C['text2']),
                ], spacing=6, alignment=ft.MainAxisAlignment.CENTER),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
            alignment=ft.alignment.center, expand=True)
        s.w['msg_field'] = ft.TextField(hint_text="Сообщение...", expand=True,
                                        border_radius=24, content_padding=ft.padding.symmetric(12,20), text_size=15, on_submit=s._send,
                                        on_change=s._on_mention_check)
        s.w['header_av'] = ft.CircleAvatar(content=ft.Text("", size=12), radius=18, bgcolor=s.C["primary"])
        s.w['header_txt'] = ft.Text("", size=16, weight=ft.FontWeight.BOLD, color=s.C["text"])
        s.w['header_sub'] = ft.Text("", size=10, color=s.C["text2"])
        s.w['typing_txt'] = ft.Text("", size=11, color=s.C["text2"], italic=True)
        s.w['progress_bar'] = ft.ProgressBar(value=0, color=s.C['primary'], bgcolor=s.C['surface2'], bar_height=3)
        s.w['progress_pct'] = ft.Text('0%', size=11, color=s.C['primary'], weight=ft.FontWeight.BOLD)
        s.w['progress_name'] = ft.Text('', size=11, color=s.C['text2'])
        s.w['progress'] = ft.Container(
            ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.UPLOAD_FILE, color=s.C['primary'], size=16),
                    s.w['progress_name'],
                    ft.Container(expand=True),
                    s.w['progress_pct'],
                ], spacing=6),
                s.w['progress_bar'],
            ], spacing=4, tight=True),
            visible=False, padding=ft.padding.symmetric(6, 12),
            bgcolor=s.C['surface'], border_radius=0,
            animate_opacity=300,
        )
        s.w['reply_bar'] = ft.Container(visible=False, bgcolor=s.C["surface2"], padding=8,
                                        border_radius=8)
        s.w['search_f'] = ft.TextField(
            hint_text="Search...", width=220, visible=False,
            border_radius=20, text_size=13,
            content_padding=ft.padding.symmetric(8, 16),
            prefix_icon=ft.Icons.SEARCH,
            border_color=s.C["surface2"],
            focused_border_color=s.C["primary"],
                                       on_submit=s._do_search)
        s._call_timer = ft.Text('00:00', color=s.C['text'], size=13, weight=ft.FontWeight.BOLD)
        s._call_ring = ft.Container()
        s.w['call_bar'] = ft.Container(visible=False, bgcolor=s.C['ok'], padding=10, border_radius=8, content=ft.Row([ft.Icon(ft.Icons.CALL, color=s.C['text']), s._call_timer, ft.IconButton(ft.Icons.MIC, icon_color=s.C['text'], icon_size=20, on_click=s._toggle_mute_call), ft.IconButton(ft.Icons.CALL_END, icon_color=s.C['err'], on_click=s._end_call)]))

        def _make_pill(label, key, active):
            return ft.Container(
                ft.Text(label, size=12, weight=ft.FontWeight.W_500,
                        color="#ffffff" if active else s.C["text2"]),
                bgcolor=s.C["primary"] if active else "transparent", shadow=ft.BoxShadow(blur_radius=12, color=s.C.get("glow",s.C["primary"]+"20")) if active else None,
                border_radius=16, padding=ft.padding.symmetric(6, 14),
                on_click=lambda e, k=key: s._filter_tab(k),
                animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            )
        s.w['sidebar_filter'] = getattr(s, '_cur_filter', 'all')
        af = s.w['sidebar_filter']
        s.w['pill_row'] = ft.Row([
            _make_pill("Все","all", af=="all"),
            _make_pill("Группы","groups", af=="groups"),
            _make_pill("Каналы","channels", af=="channels"),
            _make_pill("🤖","bots", af=="bots"),
        ], spacing=6)
        s.w['search_bar'] = ft.TextField(
            hint_text="Поиск чатов...", height=36, text_size=13,
            border_radius=12, prefix_icon=ft.Icons.SEARCH,
            bgcolor=s.C["surface2"], border_color="transparent",
            content_padding=ft.padding.symmetric(8, 12),
            focused_border_color=s.C["primary"],
            on_submit=s._do_search,
        )

        sidebar = ft.Container(ft.Column([
            ft.Container(ft.Row([
                ft.Container(
                    ft.Text("B", size=22, weight=ft.FontWeight.W_900, color="#FFFFFF",
                            text_align=ft.TextAlign.CENTER),
                    width=38, height=38, border_radius=12,
                    gradient=ft.LinearGradient(colors=[s.C["primary"], "#7C4DFF"],
                        begin=ft.alignment.top_left, end=ft.alignment.bottom_right),
                    alignment=ft.alignment.center),
                ft.Column([
                    ft.Text('BridNet', size=17, weight=ft.FontWeight.W_700, color=s.C["text"]),
                    ft.Text('Mesh Messenger', size=10, color=s.C["text2"]),
                ], spacing=0, tight=True),
                ft.Row([
                    ft.IconButton(ft.Icons.SEARCH, on_click=s._show_global_search, icon_color=s.C["text2"], icon_size=20, tooltip="Search"),
                    ft.IconButton(ft.Icons.BRIGHTNESS_6, on_click=s._toggle_theme, icon_color=s.C["text2"], icon_size=20, tooltip="Theme"),
                    ft.IconButton(ft.Icons.MORE_HORIZ, on_click=s._show_settings, icon_color=s.C["text2"], icon_size=20, tooltip="More"),
                ])
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), padding=ft.padding.symmetric(8, 12), bgcolor=s.C.get("bg_sidebar",s.C["surface"])),
            ft.Container(s.w['pill_row'], padding=ft.padding.symmetric(6, 12)),
            ft.Container(s.w['search_bar'], padding=ft.padding.symmetric(0, 12)),
            ft.Container(content=s.w['peer_list'], expand=True, padding=ft.padding.only(top=4,left=4,right=4), bgcolor=s.C.get('bg_sidebar',s.C['bg'])),
        ft.Container(
                ft.Row([
                    ft.CircleAvatar(content=ft.Text((s.db.identity_dict() or {}).get('name','?')[0].upper(), size=12), radius=18, bgcolor=s.C['primary']),
                    ft.Column([
                        ft.Text((s.db.identity_dict() or {}).get('name','?'), size=14, weight=ft.FontWeight.BOLD, color=s.C['text']),
                        ft.Text(s.db.get_username() or "No username", size=11, color=s.C["text2"])
                    ], spacing=1, expand=True),
                    ft.IconButton(ft.Icons.SETTINGS, on_click=s._show_settings, icon_color=s.C['text2'], icon_size=18, tooltip='Settings')
                ], spacing=10),
                padding=ft.padding.symmetric(10, 12), bgcolor=s.C.get("bg_sidebar",s.C["surface"]),
                border=ft.border.only(top=ft.BorderSide(1, s.C["surface2"]))),
        ], expand=True), width=320, bgcolor=s.C.get("bg_sidebar",s.C["bg"]),
                border=ft.border.only(right=ft.BorderSide(1, s.C["surface2"])))

        chat_header = ft.Container(ft.Row([
            ft.Row([
                ft.Stack([
                    s.w['header_av'],
                    ft.Container(width=8, height=8, border_radius=4,
                        border=ft.border.all(2, s.C.get("bg_main",s.C["bg"])),
                        bgcolor=s.C.get("online","#2ed573"), right=0, bottom=0),
                ], width=36, height=36, clip_behavior=ft.ClipBehavior.HARD_EDGE),
                ft.Column([
                    s.w['header_txt'],
                    ft.Row([s.w['header_sub'], s.w['typing_txt']], spacing=6),
                ], spacing=1),
            ], spacing=10),
            ft.Row([
                s.w['search_f'],
                ft.IconButton(ft.Icons.SEARCH, on_click=s._toggle_search, icon_color=s.C["text2"], icon_size=22, tooltip="Search"),
                ft.IconButton(ft.Icons.CALL, on_click=s._start_call, icon_color=s.C["text2"], icon_size=22, tooltip="Call"),
                ft.IconButton(ft.Icons.VIDEOCAM, on_click=s._start_call, icon_color=s.C["text2"], icon_size=22, tooltip="Video"),
                ft.IconButton(ft.Icons.MORE_VERT, on_click=s._show_summary, icon_color=s.C["text2"], icon_size=22, tooltip="More"),
            ], spacing=0)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        height=64, padding=ft.padding.symmetric(8, 16),
        bgcolor=s.C.get("bg_sidebar",s.C["surface"]),
        border=ft.border.only(bottom=ft.BorderSide(1, "#ffffff08")))

        input_bar = ft.Container(ft.Row([
            ft.IconButton(ft.Icons.EMOJI_EMOTIONS, on_click=s._show_stickers,
                          icon_color=s.C["text2"], icon_size=22, tooltip="Emoji"),
            ft.IconButton(ft.Icons.ATTACH_FILE, on_click=s._pick_file,
                          icon_color=s.C["text2"], icon_size=22, tooltip="Attach"),
            s.w['msg_field'],
            ft.GestureDetector(
                    content=ft.Container(
                        ft.Icon(ft.Icons.SEND, color="#FFFFFF", size=18),
                        width=42, height=42, border_radius=21,
                        gradient=ft.LinearGradient(
                            colors=[s.C["primary"], "#7C4DFF"],
                            begin=ft.alignment.top_left,
                            end=ft.alignment.bottom_right),
                        alignment=ft.alignment.center),
                    on_tap=s._send),
        ], spacing=8), padding=ft.padding.symmetric(12,16),
                bgcolor=s.C["surface"],
                border=ft.border.only(top=ft.BorderSide(1,s.C["surface2"])))

        chat = ft.Container(ft.Column([
            chat_header, s.w['progress'], s.w['call_bar'],
            ft.Divider(height=1, color=s.C["surface2"]),
            ft.Container(ft.Stack([s.w['chat_col'], s.w_empty_state], expand=True), expand=True, padding=10),
            s.w['reply_bar'], input_bar,
        ], spacing=0, expand=True), expand=True, bgcolor=s.C["bg"])

        s.page.clean()
        s.page.bgcolor = s.C.get('bg_main', s.C['bg'])

        s.page.add(ft.Row([sidebar, ft.VerticalDivider(width=1, color=s.C["surface2"]), chat],
                          spacing=0, expand=True, vertical_alignment=ft.CrossAxisAlignment.STRETCH))
        s.page.overlay.clear()
        s._load_peers()
        if not getattr(s, '_backup_done', False):
            auto_backup(); s._backup_done = True
            try:
                s._runt(s._geofence_loop())
            except RuntimeError:
                pass

        def on_close(e):
                s._runt(s.net.shutdown_presence())
        s.page.on_close = on_close

        # ════════════════════════════════════════════════════════════════
        #  HOTKEYS
        # ════════════════════════════════════════════════════════════════

    def _show_global_search(s, e):
        sf = ft.TextField(hint_text="Search...", width=350, autofocus=True, border_radius=15, prefix_icon=ft.Icons.SEARCH)
        rc = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=2)
        def _lh():
            rc.controls.clear()
            h = s.db.search_history_get(15)
            if h:
                rc.controls.append(ft.Row([ft.Text("Recent", size=12, color=s.C["text2"], weight=ft.FontWeight.BOLD), ft.TextButton("Clear", on_click=lambda ev: (s.db.search_history_clear(), _lh(), s.page.update()))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN))
                for rid, rname, rtype, ts in h:
                    ic = {"peer": ft.Icons.PERSON, "bot": ft.Icons.SMART_TOY, "group": ft.Icons.GROUP}.get(rtype, ft.Icons.PERSON)
                    rc.controls.append(ft.ListTile(leading=ft.Icon(ic, color=s.C["primary"]), title=ft.Text(rname or "?", size=13), subtitle=ft.Text(rtype, size=10, color=s.C["text2"]), on_click=lambda ev, r=rid, n=rname, t=rtype: _sel(r, n, t)))
            else:
                rc.controls.append(ft.Text("Type to search...", size=12, color=s.C["text2"]))
        def _do(ev):
            q = sf.value
            if not q or len(q) < 2: _lh(); s.page.update(); return
            res = s.db.search_global(q)
            rc.controls.clear()
            if not res: rc.controls.append(ft.Text("Not found", size=12, color=s.C["text2"]))
            for r in res:
                ic = {"peer": ft.Icons.PERSON, "bot": ft.Icons.SMART_TOY, "group": ft.Icons.GROUP}.get(r["type"], ft.Icons.PERSON)
                rc.controls.append(ft.ListTile(leading=ft.Icon(ic, color=s.C["primary"]), title=ft.Text(r["name"], size=13, color=s.C["text"]), subtitle=ft.Text(r.get("desc", r["type"])[:50], size=10, color=s.C["text2"]), on_click=lambda ev, ri=r: _sel(ri["id"], ri["name"], ri["type"])))
            s.page.update()
        sf.on_change = _do
        def _sel(rid, name, rtype):
            s.db.search_history_add(sf.value or name, rid, name, rtype)
            dlg.open = False; s.page.overlay.clear()
            if rtype == "group": s.peer_id, s.group_id = None, rid; s._load_group_msgs()
            else: s.peer_id, s.group_id = rid, None; s._load_msgs()
            s.page.overlay.clear()
        s._load_peers(); s.page.update()
        _lh()
        dlg = ft.AlertDialog(title=ft.Text("Search"), content=ft.Container(ft.Column([sf, ft.Divider(height=1), rc], spacing=8, tight=True), width=400, height=450), actions=[ft.TextButton("Close", on_click=lambda e: (setattr(dlg, "open", False), s.page.update()))])
        s._dlg(dlg)

    def _on_hotkey(s, e):
        if e.ctrl:
            if e.key == 'N': s._add_peer(None)
            elif e.key == 'F': s._toggle_search(None)
            elif e.key == 'E': s._show_export(None)
            elif e.key == 'V': s._paste_clipboard()
        if e.key == 'Escape':
            s.page.overlay.clear(); s.page.update()

    def _paste_clipboard(s):
        async def _do():
            txt = await s.page.get_clipboard_async()
            if txt and s.w.get('msg_field'):
                s.w['msg_field'].value = (s.w['msg_field'].value or "") + txt
                s.page.update()
        s._runt(_do)

    # ════════════════════════════════════════════════════════════════
    #  THEME
    # ════════════════════════════════════════════════════════════════

    def _toggle_theme(s, e):
        order = list(THEMES.keys())
        cur = next((k for k, v in THEMES.items() if v is s.C), 'dark')
        s.C = THEMES[order[(order.index(cur) + 1) % len(order)]]
        s.page.bgcolor = s.C.get("bg_main",s.C["bg"])
        s.page.theme_mode = ft.ThemeMode.DARK if s.C is THEMES['dark'] else ft.ThemeMode.DARK
        s._show_main()
        s._reload_chat()

    # ════════════════════════════════════════════════════════════════
    #  TABS / FOLDERS
    # ════════════════════════════════════════════════════════════════

    def _filter_tab(s, key):
        s._cur_filter = key
        s.w['sidebar_filter'] = key
        s.current_folder = None
        s.show_archived = (key == 'archive')
        s._show_main()
        s._reload_chat()

    def _on_tab(s, e):
        idx = e.control.selected_index
        tabs = e.control.tabs
        if idx == len(tabs) - 1:
            s.current_folder = None; s.show_archived = True
        elif idx == 0:
            s.current_folder = None; s.show_archived = False
        else:
            s.current_folder = tabs[idx].text; s.show_archived = False
        s.page.overlay.clear()
        s._load_peers()

    def _create_folder(s, e):
        f = ft.TextField(label="Имя папки", width=250)
        def go(ev):
            if f.value:
                s.db.folder_add(f.value); dlg.open = False; s.page.overlay.clear(); s._show_main(); s.page.update()
        dlg = ft.AlertDialog(title=ft.Text("📁 Новая папка"), content=f,
            actions=[ft.TextButton("Отмена", on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.TextButton("Создать", on_click=go)])
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  PEER LIST
    # ════════════════════════════════════════════════════════════════

    def _load_peers(s):
        s.w['peer_list'].controls.clear()
        for row in s.db.groups(folder=s.current_folder, archived=int(s.show_archived)):
            gid, name = row[0], row[1]
            pinned = row[3] if len(row) > 3 else 0
            muted = row[5] if len(row) > 5 else 0
            pfx = ("📌 " if pinned else "") + ("🔇 " if muted else "")
            sel = s.group_id == gid
            s.w['peer_list'].controls.append(ft.Container(
                ft.Row([
                    ft.CircleAvatar(content=ft.Icon(ft.Icons.GROUP, size=14),
                                    radius=21, bgcolor=s.C["primary"]),
                    ft.Text(f"{pfx}👥 {name}", size=13, color=s.C["text"],
                            weight=ft.FontWeight.W_500, expand=True),
                ], spacing=10),
                data=('g', gid), padding=8, border_radius=8, ink=True,
                on_click=s._select_chat, on_long_press=s._chat_ctx, animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
                bgcolor=s.C.get("active",s.C["surface2"]) if sel else None,
                border=ft.border.only(left=ft.BorderSide(3,s.C["primary"])) if sel else None, shadow=ft.BoxShadow(blur_radius=12, color=s.C.get("glow",s.C["primary"]+"20")) if sel else None,
                animate_opacity=300))

        _all_peers = s.db.peers(folder=s.current_folder, archived=int(s.show_archived))
        _so = {1:0, 2:1, 3:2, 4:4, 0:3}
        _all_peers.sort(key=lambda r: _so.get(s.db.presence_get(r[0]).get("status",0), 3))
        for row in _all_peers:
            pid, pub, name, seen, route = row[0], row[1], row[2], row[3], row[4]
            pinned = row[5] if len(row) > 5 else 0
            muted = row[7] if len(row) > 7 else 0
            if s.db.is_ignored(pid): continue
            unread =             s.db.unread_count(pid)
            _all = s.db.msgs(pid); last = [_all[-1]] if _all else []
            last_txt = (last[0][2].decode('utf-8', errors='replace')[:28] + '...') if last and last[0][2] else ''
            last_ts = last[0][3] if last else 0
            from datetime import datetime as _dt
            time_str = _dt.fromtimestamp(last_ts).strftime('%H:%M') if last_ts else ''
            
            pfx = ("📌 " if pinned else "") + ("🔇 " if muted else "")
            route_lbl = ["BLE", "WiFi", "Relay"][route] if isinstance(route, int) and route < 3 else "?"
            badge = ft.Container(
                ft.Text(str(unread), size=10, color="#FFF"),
                bgcolor=s.C["primary"], border_radius=10, animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT_BACK),
                padding=ft.padding.symmetric(2, 6), visible=unread > 0)
            sel = s.peer_id == pid
            s.w['peer_list'].controls.append(ft.Container(
                ft.Row([
                    ft.Stack([
                        ft.CircleAvatar(content=ft.Text((name or "?")[0].upper(), size=14),
                            radius=21, bgcolor=s.C["primary"]),
                        ft.Container(width=12, height=12, border_radius=6, border=ft.border.all(2, s.C['bg']),
                            bgcolor=STATUS_COLORS.get(
                                s.db.presence_get(pid)['status'], 'transparent'),
                            right=0, bottom=0)
                    ], width=42, height=42),
                    ft.Column([
                        ft.Row([ft.Text(f"{pfx}{name or pid.hex()[:8]}", size=13,
                                color=s.C["text"], weight=ft.FontWeight.W_500, expand=True),
                            ft.Text(time_str, size=10, color=s.C["text2"])], spacing=4),
                        ft.Text(last_txt or (lambda pr: pr.get('custom') or ['Offline','Online','Idle','DND','Invisible'][pr.get('status',0)] if pr.get('status',0) else route_lbl)(s.db.presence_get(pid)),
                                size=10, color=s.C["text2"]),
                    ], spacing=1, expand=True),
                    badge,
                ], spacing=10),
                data=('p', pid), padding=8, border_radius=8, ink=True,
                on_click=s._select_chat, on_long_press=s._chat_ctx, animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
                bgcolor=s.C.get("active",s.C["surface2"]) if sel else None,
                border=ft.border.only(left=ft.BorderSide(3,s.C["primary"])) if sel else None, shadow=ft.BoxShadow(blur_radius=12, color=s.C.get("glow",s.C["primary"]+"20")) if sel else None,
                animate_opacity=300))
        s.page.update()

    def _add_peer(s, e):
        nf = ft.TextField(label="Имя контакта", width=250)
        idf = ft.TextField(label="ID (hex)", width=250)
        def go(ev):
            if nf.value and idf.value:
                try:
                    pid = bytes.fromhex(idf.value.strip())
                    s.db.peer(pid, pub=b'', name=nf.value)
                    dlg.open = False; s.page.overlay.clear(); s.page.overlay.clear()
                    s._load_peers(); s.page.update()
                except: s._snack("Неверный ID", True)
        dlg = ft.AlertDialog(title=ft.Text("➕ Контакт"),
            content=ft.Column([nf, idf], tight=True, spacing=10),
            actions=[ft.TextButton("Отмена", on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.TextButton("Добавить", on_click=go)])
        s._dlg(dlg)

    def _create_group(s, e):
        nf = ft.TextField(label="Название группы", width=250)
        peers = s.db.get_peers()
        cbs = [ft.Checkbox(label=r[2] or r[0].hex()[:8], data=r[0], value=False) for r in peers]
        async def go(ev):
            if nf.value:
                members = [c.data for c in cbs if c.value]
                await s.net.group_create(nf.value, members)
                dlg.open = False; s.page.overlay.clear(); s.page.overlay.clear()
        s._load_peers(); s.page.update()
        dlg = ft.AlertDialog(title=ft.Text("👥 Группа"),
            content=ft.Column([nf, ft.Text("Участники:", size=12)] + cbs,
                              tight=True, spacing=6, scroll=ft.ScrollMode.AUTO, height=300),
            actions=[ft.TextButton("Отмена", on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.TextButton("Создать", on_click=go)])
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  CHAT CONTEXT MENU (long press)
    # ════════════════════════════════════════════════════════════════

    def _chat_ctx(s, e):
        t, cid = e.control.data
        ip = t == 'p'
        folders = [f[0] for f in s.db.folder_list()]
        items = [
            ft.ListTile(leading=ft.Icon(ft.Icons.PUSH_PIN), title=ft.Text("📌 Закрепить/Открепить"),
                        on_click=lambda ev: s._ctx_action(ip, cid, 'pin', dlg)),
            ft.ListTile(leading=ft.Icon(ft.Icons.ARCHIVE), title=ft.Text("📥 Архив"),
                        on_click=lambda ev: s._ctx_action(ip, cid, 'archive', dlg)),
            ft.ListTile(leading=ft.Icon(ft.Icons.VOLUME_OFF), title=ft.Text("🔇 Mute/Unmute"),
                        on_click=lambda ev: s._ctx_action(ip, cid, 'mute', dlg)),
        ]
        for fn in folders:
            items.append(ft.ListTile(leading=ft.Icon(ft.Icons.FOLDER),
                title=ft.Text(f"📁 → {fn}"),
                on_click=lambda ev, f=fn: s._ctx_action(ip, cid, 'folder', dlg, f)))
        if folders:
            items.append(ft.ListTile(leading=ft.Icon(ft.Icons.FOLDER_OFF),
                title=ft.Text("Убрать из папки"),
                on_click=lambda ev: s._ctx_action(ip, cid, 'folder', dlg, None)))
            
        if ip:
            items.append(ft.ListTile(leading=ft.Icon(ft.Icons.VERIFIED_USER),
                title=ft.Text("🔐 Номер безопасности"),
                on_click=lambda ev: (setattr(dlg,'open',False),
                    s.show_safety_number(cid), s.page.update())))
        else:
            items.append(ft.ListTile(leading=ft.Icon(ft.Icons.PERSON_REMOVE),
                title=ft.Text("👢 Удалить участника"),
                on_click=lambda ev: (setattr(dlg,'open',False),
                    s._show_kick_dialog(cid), s.page.update())))

        items.append(ft.ListTile(leading=ft.Icon(ft.Icons.BLOCK),
                title=ft.Text('Unignore' if s.db.is_ignored(cid) else 'Ignore'),
                on_click=lambda ev: (setattr(dlg,'open',False),
                    s.db.unignore(cid) if s.db.is_ignored(cid) else s.db.ignore(cid),
                    s.page.overlay.clear(),
                            s._load_peers(), s.page.update())))
        items.append(ft.ListTile(leading=ft.Icon(ft.Icons.DOWNLOAD),

            title=ft.Text("💾 Экспорт чата"),
            on_click=lambda ev: (setattr(dlg,'open',False), s._export_chat(cid if ip else None),
                                 s.page.update())))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, tight=True, scroll=ft.ScrollMode.AUTO), padding=10), open=True)
        s._dlg(dlg)

    def _ctx_action(s, ip, cid, act, dlg, folder=None):
        if act == 'pin':
            r = s.db.peer(cid) if ip else s.db.group(cid)
            cur = (r[5] if ip and len(r) > 5 else r[3] if not ip and len(r) > 3 else 0) if r else 0
            (s.db.pin_peer if ip else s.db.pin_group)(cid, 0 if cur else 1)
        elif act == 'archive':
            r = s.db.peer(cid) if ip else s.db.group(cid)
            cur = (r[6] if ip and len(r) > 6 else r[4] if not ip and len(r) > 4 else 0) if r else 0
            (s.db.archive_peer if ip else s.db.archive_group)(cid, 0 if cur else 1)
        elif act == 'mute':
            r = s.db.peer(cid) if ip else s.db.group(cid)
            cur = (r[7] if ip and len(r) > 7 else r[5] if not ip and len(r) > 5 else 0) if r else 0
            (s.db.mute_peer if ip else s.db.mute_group)(cid, 0 if cur else 1)
        elif act == 'folder':
            (s.db.set_peer_folder if ip else s.db.set_group_folder)(cid, folder)
        dlg.open = False; s.page.overlay.clear()
        s.page.overlay.clear()
        s._load_peers()
        s.page.update()

    # ════════════════════════════════════════════════════════════════
    #  SELECT CHAT
    # ════════════════════════════════════════════════════════════════

    def _select_chat(s, e):
        t, cid = e.control.data
        
        s.peer_id, s.group_id = (cid, None) if t == 'p' else (None, cid)
        s.reply_to = None
        s.w['reply_bar'].visible = False
        s.w_empty_state.visible = False
        if t == 'p':
            p = s.db.peer(cid)
            s.w['header_txt'].value = p[2] if p else cid.hex()[:8]
            s.w['header_av'].content = ft.Text((p[2] if p else '?')[0].upper(), size=12)
            s.w['header_sub'].value = s.db.last_seen_text(cid)
            s._load_msgs()
            s.db.mark_read(cid)
            # #11: кнопка проверки Safety Number — в chat_header
            # (доступна через long-press контакта, см. _chat_ctx)
        else:
            g = s.db.group(cid)
            s.w['header_txt'].value = f"👥 {g[1]}" if g else cid.hex()[:8]
            s.w['header_av'].content = ft.Text((g[1] if g else '?')[0].upper(), size=12)
            mc = len(s.db.group_members(cid))
            s.w['header_sub'].value = f"{mc} участник(ов)"
            s._load_group_msgs()
            s.db.mark_read_group(cid)
        s.page.overlay.clear()
        s._load_peers()

    # ════════════════════════════════════════════════════════════════
    #  MESSAGES — load from DB, no manual _bubble
    # ════════════════════════════════════════════════════════════════

    def _load_msgs(s):
        if not s.peer_id: return
        s.w_empty_state.visible = False
        s.w['chat_col'].controls.clear()
        rows = s.db.msgs(s.peer_id)
        
        if not rows:
            
            return
        for row in rows:
            mid, peer, data, ts, out, ack = row[0], row[1], row[2], row[3], row[4], row[5]
            reply, edited = row[6], row[7]
            txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
            
            reacts = s.db.reacts(mid) if mid else []
            # Poll check
            if isinstance(txt, str) and 'POLL:' in txt and txt.find('POLL:') < 10:
                pj = txt[txt.find('POLL:') + 5:]
                if s._render_poll(mid, pj, bool(out), ts):
                    continue
            vo = 0
            try:
                vo = s.db.conn.execute('SELECT viewonce FROM messages WHERE id=?', (mid,)).fetchone()
                vo = vo[0] if vo else 0
            except: vo = 0
            if vo and not out:
                s.w['chat_col'].controls.append(ft.Row([ft.Container(
                    ft.Row([ft.Icon(ft.Icons.VISIBILITY, color=s.C['primary'], size=16),
                            ft.Text('View Once', size=13, color=s.C['primary'])], spacing=8),
                    bgcolor=s.C['other'], padding=10, border_radius=12,
                    on_click=lambda e, m=mid, t=txt: s._show_viewonce(m, t), ink=True)],
                    alignment=ft.MainAxisAlignment.START))
            elif vo and out:
                s.w['chat_col'].controls.append(ft.Row([ft.Container(
                    ft.Row([ft.Icon(ft.Icons.VISIBILITY_OFF, color=s.C['text2'], size=16),
                            ft.Text('View Once sent', size=13, color=s.C['text2'])], spacing=8),
                    bgcolor=s.C['self'], padding=10, border_radius=12)],
                    alignment=ft.MainAxisAlignment.END))
            else:
                s._render_bubble(mid, txt, bool(out), ts, bool(ack), reacts, bool(edited), reply)
        s.page.update()

    def _load_group_msgs(s):
        if not s.group_id: return
        s.w_empty_state.visible = False
        s.w['chat_col'].controls.clear()
        for row in s.db.group_msgs(s.group_id):
            mid, gid, sender, data, ts = row[0], row[1], row[2], row[3], row[4]
            txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
            is_me = sender == getattr(s.net,'my_id',b'') if getattr(s.net,'my_id',b'') else False
            p = s.db.peer(sender)
            sender_name = p[2] if p else (sender.hex()[:6] if sender else "?")
            s._render_group_bubble(mid, txt, is_me, ts, sender_name)
        s.page.update()

    def _render_bubble(s, mid, txt, out, ts, ack, reacts, edited, reply_id=None):
        t_str = datetime.fromtimestamp(ts).strftime("%H:%M") if ts else ""
        edit_mark = " ✏️" if edited else ""

        # Галочки: ✓ отправлено, ✓✓ доставлено, ✓✓(синие) прочитано
        if out:
            read = getattr(s, '_read_status', {}).get(mid, False)
            if ack and read:
                ack_icon = ft.Text("✓✓", size=9, color=s.C.get("accent_light","#a29bfe"))  # read — прочитано
            elif ack:
                ack_icon = ft.Text("✓✓", size=9, color=s.C["text2"])  # серые — доставлено
            else:
                ack_icon = ft.Text("✓", size=9, color=s.C["text2"])  # одна — отправлено
        else:
            ack_icon = ft.Text("", size=9)

        meta = ft.Row([
            ft.Text(t_str, size=9, color=s.C["text2"]),
            ack_icon,
            ft.Text(edit_mark, size=9, color=s.C["text2"]),
        ], spacing=2, tight=True)
        parts.append(meta)

        if reacts:
            react_row = ft.Row([ft.Text(f"{em} {cnt}", size=11) for em, cnt in reacts], spacing=4)
            parts.append(react_row)

        bubble = ft.Container(
            ft.Column(parts, spacing=2, tight=True),
            bgcolor=s.C["self"] if out else s.C["other"],
            padding=ft.padding.symmetric(12,16), shadow=ft.BoxShadow(spread_radius=0, blur_radius=8, color="#00000020", offset=ft.Offset(0,2)),
            border_radius=ft.border_radius.only(
                top_left=16, top_right=16,
                bottom_left=4 if out else 16, bottom_right=16 if out else 4),
            alignment=ft.alignment.center_right if out else ft.alignment.center_left,
            animate_opacity=200, animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            on_long_press=lambda e, m=mid, t=txt, o=out: s._msg_menu(m, t, o))
        s.w['chat_col'].controls.append(
            ft.Row([ft.Container(bubble, expand=3)], expand=True,
            alignment=ft.MainAxisAlignment.END if out else ft.MainAxisAlignment.START))

    def _render_group_bubble(s, mid, txt, is_me, ts, sender_name):
        t_str = datetime.fromtimestamp(ts).strftime("%H:%M") if ts else ""
        parts = []
        if not is_me:
            parts.append(ft.Text(sender_name, size=10, color=s.C["primary"], weight=ft.FontWeight.BOLD))
        parts.append(ft.Text(spans=to_flet_spans(parse(txt), s.C["text"], s.font_size), selectable=True))
        parts.append(ft.Text(t_str, size=9, color=s.C["text2"]))
        bubble = ft.Container(
            ft.Column(parts, spacing=2, tight=True),
            bgcolor=s.C["self"] if is_me else s.C["other"],
            padding=ft.padding.symmetric(12,16), shadow=ft.BoxShadow(spread_radius=0, blur_radius=8, color="#00000020", offset=ft.Offset(0,2)),
            border_radius=ft.border_radius.only(
                top_left=16, top_right=16,
                bottom_left=4 if is_me else 16, bottom_right=16 if is_me else 4))
        s.w['chat_col'].controls.append(
            ft.Row([bubble], alignment=ft.MainAxisAlignment.END if is_me else ft.MainAxisAlignment.START))

    # ════════════════════════════════════════════════════════════════
    #  MESSAGE CONTEXT MENU
    # ════════════════════════════════════════════════════════════════

    def _msg_menu(s, mid, txt, out):
        items = [
            ft.ListTile(title=ft.Text("↩️ Ответить"),
                on_click=lambda e: (setattr(dlg,'open',False), s._set_reply(mid, txt), s.page.update())),
            ft.ListTile(title=ft.Text("⤵️ Переслать"),
                on_click=lambda e: (setattr(dlg,'open',False), s._show_forward(mid, txt), s.page.update())),
        ]
        if out:
            items.append(ft.ListTile(title=ft.Text("✏️ Редактировать"),
                on_click=lambda e: (setattr(dlg,'open',False), s._set_edit(mid, txt), s.page.update())))
            items.append(ft.ListTile(title=ft.Text("🗑 Удалить для всех"),
                on_click=lambda e: (setattr(dlg,'open',False), s._delete_msg(mid, True), s.page.update())))
        items.append(ft.ListTile(title=ft.Text("🗑 Удалить для себя"),
            on_click=lambda e: (setattr(dlg,'open',False), s._delete_msg(mid, False), s.page.update())))
        react_btns = [ft.TextButton(em, on_click=lambda e, em=em: (
            setattr(dlg,'open',False), s._send_react(mid, em))) for em in REACTS]
        items.insert(0, ft.Container(ft.Row(react_btns, spacing=2), padding=5))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, tight=True), padding=10))
        s._dlg(dlg)

    def _set_reply(s, mid, txt):
        s.reply_to = mid
        s.w['reply_bar'].content = ft.Row([
            ft.Text(f"↩️ {txt[:40]}...", size=11, color=s.C["text2"], expand=True),
            ft.IconButton(ft.Icons.CLOSE, icon_size=14,
                on_click=lambda e: (setattr(s,'reply_to',None),
                    setattr(s.w['reply_bar'],'visible',False), s.page.update()))])
        s.w['reply_bar'].visible = True
        s.page.update()

    def _set_edit(s, mid, txt):
        s.reply_to = ('edit', mid)
        s.w['msg_field'].value = txt
        s.w['reply_bar'].content = ft.Row([
            ft.Text("✏️ Редактирование", size=11, color=s.C["primary"], expand=True),
            ft.IconButton(ft.Icons.CLOSE, icon_size=14,
                on_click=lambda e: (setattr(s,'reply_to',None),
                    setattr(s.w['reply_bar'],'visible',False), s.page.update()))])
        s.w['reply_bar'].visible = True
        s.page.update()

    def _delete_msg(s, mid, for_all):
        async def _do():
            if s.peer_id:
                await s.net.send_delete(s.peer_id, mid, for_all)
            else:
                s.db.delete(mid)
            s._reload_chat()
        s._runt(_do)

    def _send_react(s, mid, emoji):
        if s.peer_id:
            s._runt(s.net.send_react(s.peer_id, mid, emoji))
        s._reload_chat()
        s.page.update()

    def _show_forward(s, mid, txt):
        peers = s.db.get_peers()
        items = []
        for row in peers:
            pid, name = row[0], row[2]
            items.append(ft.ListTile(
                title=ft.Text(name or pid.hex()[:8]),
                on_click=lambda e, p=pid: (setattr(dlg,'open',False),
                    s._runt(s.net.send_forward(p, getattr(s.net,'my_id',b'') or b'\x00'*8, txt, int(time()))),
                    s._snack("⤵️ Переслано"), s.page.update())))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, tight=True, scroll=ft.ScrollMode.AUTO), padding=10))
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  SEND — single source of truth: db → _load_msgs()
    # ════════════════════════════════════════════════════════════════


    def _render_poll(s, mid, poll_json, out, ts):
        import json
        try: data = json.loads(poll_json)
        except: return False
        q = data.get('question', '?')
        opts = data.get('options', [])
        votes = data.get('votes', {})
        total = sum(votes.values()) if votes else 0
        tstr = datetime.fromtimestamp(ts).strftime('%H:%M') if ts else ''
        parts = [ft.Text('\U0001f4ca ' + q, size=14, weight=ft.FontWeight.BOLD, color=s.C['text'])]
        for i, opt in enumerate(opts):
            cnt = votes.get(str(i), 0)
            pct = int(cnt / total * 100) if total > 0 else 0
            opt_row = ft.Container(
                ft.Column([
                    ft.Row([ft.Text(opt, size=14, color=s.C['text'], weight=ft.FontWeight.BOLD, expand=True),
                            ft.Text(f'{pct}%' if total else '', size=11, color=s.C['text2'])]),
                    ft.ProgressBar(value=pct/100 if total else 0,
                                   color=s.C['primary'], bgcolor=s.C['surface'], bar_height=4),
                ], tight=True, spacing=2),
                padding=ft.padding.symmetric(4, 0),
                on_click=lambda e, idx=i, m=mid, d=data: s._vote_poll(m, idx, d), ink=True)
            parts.append(opt_row)
        parts.append(ft.Row([
            ft.Text(f'{total} vote{"s" if total != 1 else ""}', size=10, color=s.C['text2']),
            ft.Text(tstr, size=9, color=s.C['text2'])],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN))
        bubble = ft.Container(ft.Column(parts, spacing=6, tight=True),
            bgcolor=s.C['self'] if out else s.C['other'], padding=12, border_radius=12, width=380)
        s.w_chatcol.controls.append(
            ft.Row([bubble], alignment=ft.MainAxisAlignment.END if out else ft.MainAxisAlignment.START))
        return True

    def _vote_poll(s, mid, option_idx, poll_data):
        import json
        votes = poll_data.get('votes', {})
        votes[str(option_idx)] = votes.get(str(option_idx), 0) + 1
        poll_data['votes'] = votes
        new_txt = '\U0001f4ca' + 'POLL:' + json.dumps(poll_data)
        s.db.conn.execute('UPDATE messages SET data=? WHERE id=?', (new_txt.encode(), mid))
        s.db.conn.commit()
        s._reload_chat()
        s.page.update()
        s._snack('Vote recorded!')

    def _send_viewonce(s, e):
        txt = (s.w['msg_field'].value or '').strip()
        if not txt or not s.peer_id: return
        s._runt(s.net.send_viewonce(s.peer_id, txt))
        s.w['msg_field'].value = ''
        s._reload_chat()
        s.page.update()

    def _show_viewonce(s, mid, txt):
        import asyncio as _a
        async def _run():
            dlg = ft.AlertDialog(modal=True, title=ft.Text('\U0001f441 View Once'),
                content=ft.Column([
                    ft.Text(spans=to_flet_spans(parse(txt), s.C['text'], s.font_size), selectable=False),
                    ft.Text('\u23f3 5 seconds', size=11, color=s.C['text2']),
                    ft.ProgressBar(value=1, color=s.C['primary'], bar_height=3),
                ], tight=True, spacing=10))
            s._dlg(dlg)
            for i in range(50, -1, -1):
                await _a.sleep(0.1)
                try:
                    dlg.content.controls[2].value = i / 50
                    s.page.update()
                except: break
            dlg.open = False; s.page.overlay.clear()
            s.db.conn.execute('DELETE FROM messages WHERE id=?', (mid,))
            s.db.conn.commit()
            s._reload_chat()
            s.page.update()
        s._runt(_run())


    def _on_hashtag(s, tag):
        if s.peer_id:
            results = s.db.search(s.peer_id, tag)
        else:
            results = s.db.search_all(tag)
        s.w['chat_col'].controls.clear()
        for row in results:
            mid, peer, data, ts, out = row[0], row[1], row[2], row[3], row[4]
            txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
            s._render_bubble(mid, txt, bool(out), ts, True, [], False)
        s.page.update()
        s._snack(f'#{tag}: {len(results)} results')


    def _on_mention_check(s, e):
        txt = s.w['msg_field'].value or ''
        if txt.endswith('@') and s.group_id:
            members = s.db.group_members(s.group_id)
            items = []
            for uid in members:
                p = s.db.peer(uid)
                name = p[2] if p and p[2] else uid.hex()[:8]
                items.append(ft.ListTile(
                    title=ft.Text(f'@{name}', size=13),
                    on_click=lambda ev, n=name: s._insert_mention(n)))
            if items:
                dlg = ft.BottomSheet(content=ft.Container(
                    ft.Column(items, tight=True, scroll=ft.ScrollMode.AUTO), padding=10))
                s._dlg(dlg)
                return
        s._on_typing_local(e)

    def _insert_mention(s, username):
        txt = s.w['msg_field'].value or ''
        if txt.endswith('@'):
            s.w['msg_field'].value = txt + username + ' '
        s.page.overlay.clear()
        s.page.update()


    def _show_summary(s, e):
        if not s.show_premium_wall('ai_summary'):
            return
        if not s.peer_id: return
        rows = s.db.msgs(s.peer_id)
        if not rows: s.snack('No messages', err=True); return
        msgs = []
        for row in rows[-100:]:
            txt = row[2].decode('utf-8', errors='replace') if isinstance(row[2], bytes) else str(row[2])
            msgs.append({'text': txt, 'out': bool(row[4])})
        s.snack('AI thinking...')
        import threading
        def run():
            result = summarize_chat(msgs)
            dlg = ft.AlertDialog(title=ft.Text('AI Summary'),
                content=ft.Text(result, size=13, color=s.C['text'], selectable=True),
                actions=[ft.TextButton('OK', on_click=lambda e: (setattr(dlg,'open',False), s.page.update()))])
            s._dlg(dlg)
        threading.Thread(target=run, daemon=True).start()

    def _show_smart_reply(s, e):
        if not s.show_premium_wall('smart_reply'):
            return
        if not s.peer_id: return
        rows = s.db.msgs(s.peer_id)
        if not rows: return
        msgs = []
        for row in rows[-10:]:
            txt = row[2].decode('utf-8', errors='replace') if isinstance(row[2], bytes) else str(row[2])
            msgs.append({'text': txt, 'out': bool(row[4])})
        import threading
        def run():
            replies = smart_reply(msgs)
            items = [ft.TextButton(r, on_click=lambda ev, t=r: (
                setattr(s.w['msg_field'], 'value', t), setattr(dlg, 'open', False), s.page.update())) for r in replies]
            dlg = ft.AlertDialog(title=ft.Text('Smart Reply'),
                content=ft.Row(items, wrap=True, spacing=8),
                actions=[ft.TextButton('Cancel', on_click=lambda e: (setattr(dlg,'open',False), s.page.update()))])
            s._dlg(dlg)
        threading.Thread(target=run, daemon=True).start()


    def _show_stories(s, e):
        s.db.delete_expired_stories()
        all_stories = s.db.get_stories()
        if not all_stories: s.snack('No stories yet'); return
        by_author = {}
        for st in all_stories:
            by_author.setdefault(st[1], []).append(st)
        items = []
        for author, stories in by_author.items():
            p = s.db.peer(author)
            name = p[2] if p and p[2] else author.hex()[:8]
            unseen = sum(1 for st in stories if not st[6])
            ring = s.C['primary'] if unseen else s.C['text2']
            items.append(ft.GestureDetector(
                content=ft.Column([
                    ft.Container(ft.CircleAvatar(content=ft.Text(name[0].upper(), size=18),
                        radius=28, bgcolor=s.C['surface2']),
                        border=ft.border.all(3, '#' + ring), border_radius=30, padding=2),
                    ft.Text(name[:10], size=10, color=s.C['text'], text_align=ft.TextAlign.CENTER),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, width=70),
                on_tap=lambda ev, a=author: s._view_story(a)))
        items.insert(0, ft.GestureDetector(
            content=ft.Column([
                ft.Container(ft.CircleAvatar(content=ft.Icon(ft.Icons.ADD, size=18),
                    radius=28, bgcolor=s.C['surface2']),
                    border=ft.border.all(3, s.C['ok']), border_radius=30, padding=2),
                ft.Text('My Story', size=10, color=s.C['primary'], text_align=ft.TextAlign.CENTER),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, width=70),
            on_tap=s._create_story))
        dlg = ft.BottomSheet(content=ft.Container(ft.Column([
            ft.Text('Stories', size=17, weight=ft.FontWeight.BOLD, color=s.C['text']),
            ft.Row(items, scroll=ft.ScrollMode.AUTO, spacing=8)], spacing=10), padding=15))
        s._dlg(dlg)

    def _create_story(s, e):
        tf = ft.TextField(label='Your story...', width=300, multiline=True, max_lines=5)
        ttl_dd = ft.Dropdown(label='Expires', width=150,
            options=[ft.dropdown.Option(key=str(v), text=k) for k, v in
                     [('1 hour', 3600), ('6 hours', 21600), ('24 hours', 86400)]], value='86400')
        def post(ev):
            txt = (tf.value or '').strip()
            if not txt: return
            from time import time as _t
            sid, ts = os.urandom(8), int(_t())
            ttl = int(ttl_dd.value or 86400)
            my_id = s.net.id if s.net.id else os.urandom(8)
            s.db.add_story(sid, my_id, txt.encode(), ts, ts + ttl)
            dlg.open = False; s.page.overlay.clear(); s.page.update(); s.snack('Story posted!')
        dlg = ft.AlertDialog(title=ft.Text('New Story'),
            content=ft.Column([tf, ttl_dd], tight=True, spacing=10),
            actions=[ft.TextButton('Cancel', on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.TextButton('Post', on_click=post)])
        s._dlg(dlg)

    def _view_story(s, author):
        stories = s.db.get_stories(author)
        if not stories: return
        idx = [0]
        def show():
            st = stories[idx[0]]
            txt = st[2].decode('utf-8', errors='replace') if isinstance(st[2], bytes) else str(st[2])
            tstr = datetime.fromtimestamp(st[3]).strftime('%H:%M')
            import time as _t
            rem = max(0, st[4] - int(_t.time()))
            p = s.db.peer(author)
            name = p[2] if p and p[2] else author.hex()[:8]
            dlg.content = ft.Container(ft.Column([
                ft.Row([ft.Text(name, size=14, weight=ft.FontWeight.BOLD, color=s.C['text']),
                        ft.Text(tstr, size=11, color=s.C['text2'])],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(), ft.Text(txt, size=16, color=s.C['text']),
                ft.Text(f'Expires in {rem//3600}h {rem%3600//60}m', size=10, color=s.C['text2']),
                ft.Text(f'{idx[0]+1}/{len(stories)}', size=11, color=s.C['text2']),
            ], spacing=12), width=350, padding=20)
            s.db.mark_story_seen(st[0]); s.page.update()
        def nxt(ev):
            if idx[0] < len(stories) - 1: idx[0] += 1; show()
            else: dlg.open = False; s.page.overlay.clear(); s.page.update()
        dlg = ft.AlertDialog(title=ft.Text('Story'), content=ft.Text('...'),
            actions=[ft.TextButton('Next' if len(stories) > 1 else 'Close', on_click=nxt)])
        s._dlg(dlg); show()

    def _send(s, e):
            txt = (s.w['msg_field'].value or "").strip()
            if not txt: return
            async def _do():
                if s.group_id:
                    await s.net.group_msg(s.group_id, txt)
                elif s.peer_id:
                    if isinstance(s.reply_to, tuple) and s.reply_to[0] == 'edit':
                        await s.net.send_edit(s.peer_id, s.reply_to[1], txt)
                    else:
                        await s.net.send_msg(s.peer_id, txt,
                            s.reply_to if isinstance(s.reply_to, bytes) else None)
                s._reload_chat()
            s._runt(_do)
            s.w['msg_field'].value = ""
            s.reply_to = None; s.w['reply_bar'].visible = False
            s.page.update()


    def _send_destruct(s, e):
        opts = [("5 сек", 5), ("1 мин", 60), ("1 час", 3600), ("1 день", 86400)]
        items = []
        for label, secs in opts:
            items.append(ft.ListTile(title=ft.Text(f"🔥 {label}"),
                on_click=lambda ev, sc=secs: (setattr(dlg,'open',False),
                    s._do_send_destruct(sc), s.page.update())))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, tight=True), padding=10))
        s._dlg(dlg)

    def _do_send_destruct(s, secs):
        txt = (s.w['msg_field'].value or "").strip()
        if not txt or (not s.peer_id and not s.group_id): return
        target = s.peer_id or s.group_id
        s._runt(s.net.send_msg(target, txt, destruct=secs))
        s.w['msg_field'].value = ""
        s._reload_chat()

    # ════════════════════════════════════════════════════════════════
    #  TYPING — throttled, 3 sec
    # ════════════════════════════════════════════════════════════════

    def _on_typing_local(s, e):
        if not s.peer_id: return
        now = time()
        if now - s._last_typing < 3: return
        s._last_typing = now
        async def _t(): await s.net.send_typing(s.peer_id)
        s._runt(_t)

    # ════════════════════════════════════════════════════════════════
    #  NETWORK CALLBACKS — no manual bubble, only _reload_chat
    # ════════════════════════════════════════════════════════════════

    def _on_msg(s, from_id, data):
        if s.db.is_ignored(from_id): return
        if from_id == s.peer_id:
            s._reload_chat()
        elif not s.db.is_muted(from_id):
            preview = ""
            if s.db.get_setting('notif_preview') != '0':
                txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
                preview = txt[:40]
            else:
                preview = "💬 Новое сообщение"
            s._snack(preview)
            if s.db.get_setting('notif_sound') != '0':
                try: __import__('playsound').playsound('notif.mp3',False)
                except: pass
            if s.db.get_setting('notif_desktop') != '0':
                try: __import__('plyer').notification.notify(title="BRIDNET",message=preview[:80],timeout=3)
                except: pass
            
        s.page.overlay.clear()
        s._load_peers()

    def _on_peer(s, pid, name, online):
        s.page.overlay.clear()
        s._load_peers()

    def _on_peer_presence(s, from_id, p):
        s.page.overlay.clear()
        s._load_peers()

    def _on_typing(s, from_id):
        if from_id == s.peer_id:
            s.w['typing_txt'].value = "печатает..."
            s.page.update()
            async def clear():
                await asyncio.sleep(3)
                s.w['typing_txt'].value = ""
                s.page.update()
            s._runt(clear())

    def _on_group_msg(s, gid, sender, data):
        if gid == s.group_id:
            s._load_group_msgs()
        s.page.overlay.clear()
        s._load_peers()

    # ════════════════════════════════════════════════════════════════
    #  FILE TRANSFER
    # ════════════════════════════════════════════════════════════════

    def _pick_file(s, e):
        def on_pick(ev: ft.FilePickerResultEvent):
            if ev.files:
                for f in ev.files:
                    fp = f.path
                    if is_image(fp) and not is_gif(fp): fp = compress_image(fp)
                    if s.peer_id:
                        s._runt(s.net.send_file(s.peer_id, fp))
                    elif s.group_id:
                        s._runt(s.net.send_file(s.group_id, fp))
        picker = ft.FilePicker(on_result=on_pick)
        s.page.overlay.clear()
        s.page.overlay.append(picker)
        s.page.update()
        picker.pick_files(allow_multiple=True)

    def _on_file_progress(s, fid, recv, total):
        if total > 0:
            s._file_pct = recv / total
            s._file_recv = recv
            s._file_total = total
            s._file_name = fid.hex()[:8] if isinstance(fid, bytes) else str(fid)[:8]
            if not getattr(s, "_prog_running", False):
                s._prog_running = True
                s._runt(s._progress_loop())

    async def _progress_loop(s):
        s._file_done = False
        while True:
            pct = getattr(s, "_file_pct", 0)
            recv = getattr(s, "_file_recv", 0)
            total = getattr(s, "_file_total", 0)
            name = getattr(s, "_file_name", "")
            s.w["progress_bar"].value = pct
            s.w["progress_pct"].value = f"{int(pct*100)}%"
            s.w["progress_name"].value = f"{name}  ({recv//1024}/{total//1024} KB)"
            s.w["progress"].visible = True
            s.page.update()
            if getattr(s, "_file_done", False):
                await asyncio.sleep(1.5)
                s.w["progress"].visible = False
                s.page.update()
                s._snack(f"✅ {getattr(s, '_file_done_name', '')}")
                s._reload_chat()
                break
            await asyncio.sleep(0.3)
        s._prog_running = False

    def _on_file_complete(s, fid, filepath):
        from os import path
        s._file_pct = 1.0
        s._file_done = True
        s._file_done_name = path.basename(filepath)

    # ════════════════════════════════════════════════════════════════
    #  VOICE RECORDING
    # ════════════════════════════════════════════════════════════════

    def _record_voice(s, e):
        target = s.peer_id or s.group_id
        if not target: return
        s._snack("🎤 5 сек...")
        async def rec():
            try:
                pcm = await asyncio.get_event_loop().run_in_executor(None, s._rec_sync)
                fid = urandom(8)
                fp = path.join(tempfile.gettempdir(), f"{fid.hex()}.pcm")
                with open(fp, 'wb') as f: f.write(pcm)
                await s.net.send_file(target, fp)
                s._snack("🎤 Отправлено")
            except Exception as ex:
                s._snack(f"🎤 Ошибка: {ex}", True)
        s._runt(rec())

    def _rec_sync(s):
        import pyaudio
        pa = pyaudio.PyAudio()
        st = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                    input=True, frames_per_buffer=1024)
        frames = [st.read(1024, exception_on_overflow=False)
                for _ in range(int(16000/1024*5))]
        st.stop_stream(); st.close(); pa.terminate()
        return b''.join(frames)


    # ════════════════════════════════════════════════════════════════
    #  CALLS
    # ════════════════════════════════════════════════════════════════


    def _toggle_mute_call(s, e):
        s._call_muted = not getattr(s, '_call_muted', False)
        if s.net.call:
            if s._call_muted:
                s.net.call.mute()
            else:
                s.net.call.unmute()
        e.control.icon = ft.Icons.MIC_OFF if s._call_muted else ft.Icons.MIC
        e.control.icon_color = s.C['err'] if s._call_muted else s.C['text']
        s.page.update()


    async def _call_pulse_loop(s):
        import asyncio
        while s.in_call:
            s._call_sec += 1
            mins, secs = divmod(s._call_sec, 60)
            if s._call_timer:
                s._call_timer.value = f'{mins:02d}:{secs:02d}'
            try:
                s.page.update()
            except Exception:
                break
            await asyncio.sleep(1)


    def _start_call(s, e):
        if not s.peer_id or s.in_call:
            return
        s._runt(s.net.call_start(s.peer_id))
        s.in_call = True
        s._call_sec = 0
        s._call_muted = False
        if s._call_timer:
            s._call_timer.value = '00:00'
        s.w['call_bar'].visible = True
        s.page.update()
        import asyncio
        s.page.run_task(s._call_pulse_loop)


    def _on_call(s, from_id):
        import asyncio
        if s.in_call:
            s._runt(s.net.call_end(from_id))
            return
        p = s.db.peer(from_id)
        if s.db.priv_get('allow_calls') == 'contacts' and not p:
            return
        name = p[2] if p and len(p) > 2 else from_id.hex()[:8]
        def accept(ev):
            dlg.open = False; s.page.overlay.clear()
            s.in_call = True
            s._call_sec = 0
            s._call_muted = False
            if s._call_timer:
                s._call_timer.value = '00:00'
            s.w['call_bar'].visible = True
            s._runt(s.net.call_accept(from_id))
            s.page.run_task(s._call_pulse_loop)
            s.page.update()
        def decline(ev):
            dlg.open = False; s.page.overlay.clear()
            s._runt(s.net.call_end(from_id))
            s.page.update()
        dlg = ft.AlertDialog(
            title=ft.Text(f'\U0001f4de {name}'),
            content=ft.Text('Incoming call...'),
            actions=[
                ft.TextButton('Decline', on_click=decline),
                ft.ElevatedButton('Accept', on_click=accept, bgcolor=s.C['ok'])])
        s._dlg(dlg)
        async def _timeout():
            await asyncio.sleep(30)
            if dlg.open:
                decline(None)
        s._runt(_timeout())


    def _end_call(s, e):
        if s.peer_id:
            s._runt(s.net.call_end(s.peer_id))
        s.in_call = False
        s.w['call_bar'].visible = False
        if s._call_timer:
            s._call_timer.value = '00:00'
        s.page.update()


    def _on_call_end(s):
        s.in_call = False
        s.w['call_bar'].visible = False
        if s._call_timer:
            s._call_timer.value = '00:00'
        s._snack('\U0001f4de Call ended')
        try:
            s.page.update()
        except Exception:
            pass


    def _toggle_search(s, e):
        s.w['search_f'].visible = not s.w['search_f'].visible
        if not s.w['search_f'].visible:
            s.w['search_f'].value = ""
            s._reload_chat()
        s.page.update()

    def _do_search(s, e):
        q = (s.w['search_f'].value or "").strip()
        if not q: return
        if s.peer_id:
            results = s.db.search(s.peer_id, q)
        else:
            results = s.db.search_all(q)
        s.w['chat_col'].controls.clear()
        for row in results:
            mid, peer, data, ts, out = row[0], row[1], row[2], row[3], row[4]
            txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
            hl = re.sub(f"({re.escape(q)})", r"[\1]", txt, flags=re.IGNORECASE)
            s._render_bubble(mid, hl, bool(out), ts, True, [], False)
        s.page.update()

    # ════════════════════════════════════════════════════════════════
    #  GALLERY
    # ════════════════════════════════════════════════════════════════

    def _show_gallery(s, e):
        if not s.peer_id: return
        media = s.db.search_media(s.peer_id)
        items = []
        for row in media:
            data = row[2]
            txt = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else str(data)
            if path.isfile(txt):
                items.append(ft.Image(src=txt, width=100, height=100, fit=ft.ImageFit.COVER,
                                      border_radius=8))
            else:
                items.append(ft.Container(ft.Text(path.basename(txt)[:15], size=10, color=s.C["text2"]),
                    width=100, height=100, bgcolor=s.C["surface2"], border_radius=8,
                    alignment=ft.alignment.center))
        if not items:
            items.append(ft.Text("Нет медиа", color=s.C["text2"]))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column([ft.Text("🖼 Медиа", size=16, weight=ft.FontWeight.BOLD, color=s.C["text"]),
                        ft.Row(items, wrap=True, spacing=5)],
                       spacing=10), padding=15))
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  STICKERS
    # ════════════════════════════════════════════════════════════════

    def _show_stickers(s, e):
        packs = sticker_packs()
        items = []
        for pack_name, files in packs.items():
            items.append(ft.Text(pack_name, size=12, weight=ft.FontWeight.BOLD, color=s.C["primary"]))
            row = []
            for fp in files[:20]:
                row.append(ft.GestureDetector(
                    content=ft.Image(src=fp, width=48, height=48, fit=ft.ImageFit.CONTAIN),
                    on_tap=lambda e, f=fp: (setattr(dlg,'open',False),
                        s._send_sticker(f), s.page.update())))
            items.append(ft.Row(row, wrap=True, spacing=4))
        if not items:
            items.append(ft.Text("Нет стикеров. Добавьте в uploads/stickers/", color=s.C["text2"]))
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, scroll=ft.ScrollMode.AUTO, spacing=8), padding=15))
        s._dlg(dlg)

    def _send_sticker(s, filepath):
        target = s.peer_id or s.group_id
        if target:
            s._runt(s.net.send_file(target, filepath))

    # ════════════════════════════════════════════════════════════════
    #  POLLS
    # ════════════════════════════════════════════════════════════════

    def _create_poll(s, e):
        if not s.peer_id and not s.group_id: return
        qf = ft.TextField(label='Question', width=350, autofocus=True)
        opt_col = ft.Column([], tight=True, spacing=6)
        def make_opt(i):
            return ft.TextField(label=f'Option {i+1}', width=350)
        for i in range(4):
            opt_col.controls.append(make_opt(i))
        def add_opt(ev):
            if len(opt_col.controls) < 10:
                opt_col.controls.append(make_opt(len(opt_col.controls)))
                s.page.update()
        multi = ft.Checkbox(label='Multiple choice', value=False)
        anon = ft.Checkbox(label='Anonymous', value=True)
        def go(ev):
            q = qf.value
            os_ = [o.value for o in opt_col.controls if o.value]
            if not q or len(os_) < 2: return
            target = s.peer_id or s.group_id
            pid = s.polls.create(target, q, os_, multi.value, correct_idx=None)
            # Build poll message with embedded poll_id
            import json
            poll_data = json.dumps({'poll_id': pid.hex() if isinstance(pid, bytes) else str(pid),
                                    'question': q, 'options': os_, 'multi': multi.value, 'anon': anon.value})
            txt = chr(0x1F4CA) + 'POLL:' + poll_data
            if s.peer_id:
                s._runt(s.net.send_msg(s.peer_id, txt))
            elif s.group_id:
                s._runt(s.net.group_msg(s.group_id, txt))
            dlg.open = False; s.page.overlay.clear()
            s._reload_chat()
            s.page.update()
        dlg = ft.AlertDialog(title=ft.Text(chr(0x1F4CA) + ' Create Poll'),
            content=ft.Column([qf, ft.Divider(height=1),
                ft.Text('Options (2-10)', size=12, color=s.C['text2']),
                opt_col, ft.TextButton('+ Add option', on_click=add_opt),
                ft.Divider(height=1), multi, anon],
                tight=True, spacing=8, scroll=ft.ScrollMode.AUTO, height=400, width=380),
            actions=[ft.TextButton('Cancel', on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.ElevatedButton('Create', on_click=go, bgcolor=s.C['primary'])])
        s._dlg(dlg)
    def _show_export(s, e):
        if not s.peer_id: return
        s._export_chat(s.peer_id)

    def _export_chat(s, peer_id):
        if not peer_id: return
        items = [
            ft.ListTile(title=ft.Text("📄 JSON"), on_click=lambda e: (
                setattr(dlg,'open',False), export_chat_json(s.db, peer_id), s._snack("📄 export.json"), s.page.update())),
            ft.ListTile(title=ft.Text("🌐 HTML"), on_click=lambda e: (
                setattr(dlg,'open',False), export_chat_html(s.db, peer_id), s._snack("🌐 export.html"), s.page.update())),
            ft.ListTile(title=ft.Text("📝 TXT"), on_click=lambda e: (
                setattr(dlg,'open',False), export_chat_txt(s.db, peer_id), s._snack("📝 export.txt"), s.page.update())),
        ]
        dlg = ft.BottomSheet(content=ft.Container(
            ft.Column(items, tight=True), padding=10))
        s._dlg(dlg)

    # ════════════════════════════════════════════════════════════════
    #  SETTINGS
    # ════════════════════════════════════════════════════════════════


    def _show_custom_theme(s, e):
        fields = {}
        keys = ['bg', 'surface', 'primary', 'text', 'self', 'other']
        for k in keys:
            fields[k] = ft.TextField(label=k, value=s.C.get(k, ''), width=120, text_size=12)
        wallpaper_path = ft.TextField(label='Wallpaper path', width=280,
                                       value=getattr(s, 'wallpaper', ''))
        def apply(ev):
            for k in keys:
                v = fields[k].value.strip()
                if v and len(v) == 6:
                    s.C[k] = v
            wp = wallpaper_path.value.strip()
            if wp and os.path.isfile(wp):
                s.wallpaper = wp
            else:
                s.wallpaper = ''
            import json
            s.db.get_setting('custom_theme', json.dumps(s.C))
            s.db.get_setting('wallpaper', getattr(s, 'wallpaper', ''))
            dlg.open = False; s.page.overlay.clear()
            s.page.bgcolor = s.C.get("bg_main",s.C["bg"])
            s._show_main()
            s._reload_chat()
            s.page.update()
            s._snack('Theme applied!')
        dlg = ft.AlertDialog(title=ft.Text('Custom Theme'),
            content=ft.Column([
                ft.Text('Hex colors (without #)', size=11, color=s.C['text2']),
                ft.Row([fields[k] for k in keys[:3]], spacing=8),
                ft.Row([fields[k] for k in keys[3:]], spacing=8),
                ft.Divider(), wallpaper_path,
            ], tight=True, spacing=8, width=400),
            actions=[ft.TextButton('Cancel', on_click=lambda e: (setattr(dlg,'open',False), s.page.update())),
                     ft.TextButton('Apply', on_click=apply)])
        s._dlg(dlg)

    def _show_settings(s, e):
        idict = s.db.identity_dict()
        name = idict.get('name', '?') if idict else '?'
        uname = s.db.get_username() or ""

        name_f = ft.TextField(label="👤 Имя", value=name, width=280)
        uname_f = ft.TextField(label="@username", value=uname, width=280)

        notif_sound = ft.Switch(label="🔔 Звук", value=s.db.get_setting('notif_sound') != '0')
        notif_desktop = ft.Switch(label="💻 Desktop", value=s.db.get_setting('notif_desktop') != '0')
        notif_preview = ft.Switch(label="👁 Превью", value=s.db.get_setting('notif_preview') != '0')
        notif_vibro = ft.Switch(label="📳 Вибрация", value=s.db.get_setting('notif_vibro') != '0')
        dnd_on = ft.Switch(label="🔕 DND", value=s.db.get_setting('dnd_enabled') == '1')
        dnd_from = ft.TextField(label="С", value=s.db.get_setting('dnd_from') or '23', width=80)
        dnd_to = ft.TextField(label="До", value=s.db.get_setting('dnd_to') or '07', width=80)

        priv_online = ft.Dropdown(label="Онлайн", width=250,
            options=[ft.dropdown.Option(v) for v in ["all","contacts","nobody"]],
            value=s.db.priv_get('show_online','all'))
        priv_calls = ft.Dropdown(label="Звонки", width=250,
            options=[ft.dropdown.Option(v) for v in ["all","contacts"]],
            value=s.db.priv_get('allow_calls','all'))
        priv_avatar = ft.Dropdown(label="👤 Аватар", width=250,
            options=[ft.dropdown.Option(v) for v in ["all","contacts","nobody"]],
            value=s.db.priv_get('show_avatar','all'))
        priv_typing = ft.Dropdown(label="✏️ Печатает", width=250,
            options=[ft.dropdown.Option(v) for v in ["all","contacts","nobody"]],
            value=s.db.priv_get('show_typing','all'))
        priv_read = ft.Dropdown(label="📖 Прочитано", width=250,
            options=[ft.dropdown.Option(v) for v in ["all","contacts","nobody"]],
            value=s.db.priv_get('show_read','all'))
        auto_delete = ft.Dropdown(label="⏱ Авто-удал.", width=250,
            options=[ft.dropdown.Option(key=v,text=k) for k,v in [("Выкл","off"),("1ч","3600"),("1д","86400"),("1н","604800")]],
            value=s.db.get_setting('auto_delete') or 'off')

        has_totp = bool(s.db.get_totp())
        has_pass = bool(s.db.get_setting("passcode"))
        mt = s.db.get_setting('mesh_transport') or 'auto'
        ra = s.db.get_setting('relay_addr') or ''

        mesh_dd = ft.Dropdown(label="📡 Транспорт", width=250,
            options=[ft.dropdown.Option(key=v,text=k) for k,v in [("Auto","auto"),("BLE","ble"),("WiFi","wifi")]],
            value=mt)
        relay_sw = ft.Switch(label="🔄 Relay", value=s.db.get_setting('relay_enabled') != '0')
        relay_f = ft.TextField(label="Relay addr", value=ra, width=250)
        be_relay_sw = ft.Switch(label="🌐 Relay node", value=s.db.get_setting('be_relay') == '1')
        font_dd = ft.Dropdown(label="🔤 Font", width=150,
            options=[ft.dropdown.Option(key=str(v),text=str(v)) for v in [12,13,14,15,16,18,20]],
            value=str(s.font_size))

        def save(ev):
            try:
                import traceback
                if name_f.value and idict:
                    s.db.set_identity('name', name_f.value)
                    s.db.conn.commit()
                if uname_f.value and re.match(r'^[a-z0-9_]{5,32}$',uname_f.value):
                    s.db.set_username(uname_f.value)
                for k,w in [('notif_sound',notif_sound),('notif_desktop',notif_desktop),
                            ('notif_preview',notif_preview),('notif_vibro',notif_vibro)]:
                    s.db.set_setting(k,'1' if w.value else '0')
                s.db.set_setting('dnd_enabled','1' if dnd_on.value else '0')
                s.db.set_setting('dnd_from',dnd_from.value or '23')
                s.db.set_setting('dnd_to',dnd_to.value or '07')
                for k,w in [('show_online',priv_online),('allow_calls',priv_calls),
                            ('show_avatar',priv_avatar),('show_typing',priv_typing),('show_read',priv_read)]:
                    s.db.priv_set(k,w.value or 'all')
                s.db.set_setting('auto_delete',auto_delete.value or 'off')
                s.db.set_setting('mesh_transport',mesh_dd.value or 'auto')
                s.db.set_setting('relay_enabled','1' if relay_sw.value else '0')
                s.db.set_setting('relay_addr',relay_f.value or '')
                s.db.set_setting('be_relay','1' if be_relay_sw.value else '0')
                nf = int(font_dd.value or 14); s.db.set_setting('fontsize',str(nf)); s.font_size = nf
                print('[SAVE] Success'); dlg.open = False; s.page.overlay.clear(); s.page.bgcolor = s.C.get('bg_main', s.C['bg']); s._snack("✅ Сохранено"); s.page.bgcolor = s.C.get('bg_main', s.C['bg']); s.page.update()

            except Exception as _e:
                import traceback; traceback.print_exc()
                s._snack(f'Save error: {_e}', True)
        def setup_2fa(ev):
            secret=totp_secret(); s.db.set_totp(secret); uri=totp_uri(secret); code=totp_code(secret)
            dlg.open = False; s.page.overlay.clear()
            info = ft.AlertDialog(title=ft.Text("🔐 2FA"),
                content=ft.Column([ft.Text("URI:",size=11),
                    ft.TextField(value=uri,read_only=True,width=350,multiline=True),
                    ft.Text(f"Code: {code}",size=14,weight=ft.FontWeight.BOLD)],tight=True,spacing=8),
                actions=[ft.TextButton("OK",on_click=lambda e:(setattr(info,'open',False),s.page.update()))])
            s._dlg(info)

        def setup_passcode(ev):
            pf = ft.TextField(label="PIN(4-6)",password=True,width=200,max_length=6)
            def go2(ev2):
                if pf.value and 4<=len(pf.value)<=6 and pf.value.isdigit():
                    s.db.set_setting("passcode",passcode_hash(pf.value))
                    pin_dlg.open=False; s._snack("🔒 PIN set"); s.page.update()
            pin_dlg = ft.AlertDialog(title=ft.Text("🔒 PIN"),content=pf,
                actions=[ft.TextButton("OK",on_click=go2)])
            dlg.open=False; s._dlg(pin_dlg)

        def make_backup(ev):
            bp=create_backup(); dlg.open=False; s._snack(f"💾 {bp}"); s.page.update()

        def delete_account(ev):
            def yes(e2):
                for t in ['identity','peers','msgs','groups','settings']:
                    try: s.db.conn.execute(f"DELETE FROM {t}")
                    except: pass
                s.db.conn.commit(); cd.open=False; s._snack("🗑 Deleted"); s.page.update()
            cd = ft.AlertDialog(modal=True,title=ft.Text("🗑 Delete account?"),
                content=ft.Text("All data will be destroyed!"),
                actions=[ft.TextButton("Cancel",on_click=lambda e:(setattr(cd,'open',False),s.page.update())),
                         ft.ElevatedButton("DELETE",bgcolor=s.C['err'],color="#FFF",on_click=yes)])
            dlg.open=False; s._dlg(cd)

        def show_mesh(ev):
            nd=getattr(s.net,'mesh_nodes',[]); la=getattr(s.net,'mesh_latency',0)
            tr=s.db.get_setting('mesh_transport') or 'auto'; rl=s.db.get_setting('be_relay')=='1'
            md=ft.AlertDialog(title=ft.Text("📊 Mesh Status"),
                content=ft.Column([ft.Text(f"Transport: {tr.upper()}",size=14),
                    ft.Text(f"Nodes: {len(nd)}",size=14),ft.Text(f"Latency: {la}ms",size=14),
                    ft.Text(f"Relay: {'ON' if rl else 'OFF'}",size=14)],tight=True,spacing=8),
                actions=[ft.TextButton("OK",on_click=lambda e:(setattr(md,'open',False),s.page.update()))])
            dlg.open=False; s._dlg(md)

        sec=[ft.TextButton("🔐 2FA"+(" ✅" if has_totp else ""),on_click=setup_2fa),
             ft.TextButton("🔒 PIN"+(" ✅" if has_pass else ""),on_click=setup_passcode),
             ft.TextButton("💾 Backup",on_click=make_backup),
             ft.TextButton("📡 Status",on_click=s._show_set_status),
             ft.TextButton("📊 Mesh",on_click=show_mesh),
             ft.TextButton("🗑 Delete",on_click=delete_account),
            ft.TextButton("⭐ Premium",on_click=s.show_premium_page)]

        tabs=ft.Tabs(tabs=[
            ft.Tab(text="👤",content=ft.Container(ft.Column([name_f,uname_f],spacing=12),padding=15)),
            ft.Tab(text="🔔",content=ft.Container(ft.Column([notif_sound,notif_desktop,notif_preview,notif_vibro,ft.Divider(),dnd_on,ft.Row([dnd_from,ft.Text("—"),dnd_to],spacing=8)],spacing=8),padding=15)),
            ft.Tab(text="🔒",content=ft.Container(ft.Column([priv_online,priv_calls,priv_avatar,priv_typing,priv_read,ft.Divider(),auto_delete],spacing=10,scroll=ft.ScrollMode.AUTO),padding=15)),
            ft.Tab(text="🛡",content=ft.Container(ft.Column([ft.Row(sec[:3],wrap=True),ft.Row(sec[3:],wrap=True)],spacing=12),padding=15)),
            ft.Tab(text="📡",content=ft.Container(ft.Column([mesh_dd,ft.Divider(),relay_sw,relay_f,ft.Divider(),be_relay_sw],spacing=10,scroll=ft.ScrollMode.AUTO),padding=15)),
            ft.Tab(text="🎨",content=ft.Container(ft.Column([ft.TextButton("🌙 Theme",on_click=s._toggle_theme),font_dd],spacing=12),padding=15)),
        ],selected_index=0,height=420,label_color=s.C["primary"],unselected_label_color=s.C["text2"])

        dlg=ft.AlertDialog(title=ft.Text("⚙️ Settings"),
            content=ft.Container(tabs,width=460,height=460),
            actions=[ft.TextButton("Cancel",on_click=lambda e:(setattr(dlg,'open',False),s.page.update())),
                     ft.TextButton("💾 Save",on_click=save)])
        s._dlg(dlg)


    def _show_set_status(s, e):
        opts = [
            ("🟢 Online", 1), ("🌙 Idle", 2),
            ("⛔ Do Not Disturb", 3), ("👻 Invisible", 4),
        ]
        custom_f = ft.TextField(label="Custom status", width=250,
                                value=s.net.activity.custom)
        items = []
        for label, val in opts:
            items.append(ft.ListTile(
                title=ft.Text(label),
                on_click=lambda ev, v=val: (
                    setattr(dlg, 'open', False),
                    [None, s.net.activity.set_online,
                    lambda: s.net.activity._set(2),
                    s.net.activity.set_dnd,
                    s.net.activity.set_invisible][v](),
                    s.page.update())))
        def save_custom(ev):
            s.net.activity.set_custom(custom_f.value or "")
            dlg.open = False; s.page.overlay.clear()
            s.page.update()
        items.append(ft.Container(
            ft.Row([custom_f,
                    ft.IconButton(ft.Icons.CHECK, on_click=save_custom)]),
            padding=10))
        dlg = ft.BottomSheet(
            content=ft.Container(
                ft.Column(items, tight=True, scroll=ft.ScrollMode.AUTO),
                padding=10))
        s._dlg(dlg)


async def main(page: ft.Page):
    app = App(page)
    await app.async_run()

if __name__ == '__main__':
    ft.run(target=main)
def show_mesh_dashboard(s, e):
    """Mesh Network Dashboard — показывает статус всех транспортов."""
    # Получаем stats из mesh_manager (если подключен)
    mesh = getattr(s.net, 'mesh', None)
    stats = mesh.get_stats() if mesh else {
        'tx': 0, 'rx': 0, 'tx_bytes': 0, 'rx_bytes': 0,
        'active_peers': 0, 'transports': {},
        'dtn_store': 0, 'dht_nodes': 0,
    }
    transports = stats.get('transports', {})

    def _icon(on):
        return ft.Icon(ft.Icons.CHECK_CIRCLE, color=s.C['ok'], size=16) \
            if on else ft.Icon(ft.Icons.CANCEL, color=s.C['err'], size=16)

    # ── Transport Status ──────────────────────────────
    transport_rows = []
    for name, active in transports.items():
        transport_rows.append(
            ft.Row([
                _icon(active),
                ft.Text(name.upper(), size=13, weight=ft.FontWeight.BOLD,
                        color=s.C['text'], width=60),
                ft.Text('Active' if active else 'Off', size=12,
                        color=s.C['ok'] if active else s.C['text2']),
            ], spacing=8)
        )

    # ── Peer Routes ───────────────────────────────────
    peer_rows = []
    if mesh:
        for p in mesh.peers.all_alive()[:20]:
            routes = mesh.get_peer_routes(p.id)
            route_txt = ', '.join(
                f"{r['route']}({r['latency_ms']:.0f}ms)"
                for r in routes
            ) or 'discovering...'
            name_hex = p.id.hex()[:8] if isinstance(p.id, bytes) else str(p.id)[:8]
            peer_rows.append(
                ft.Row([
                    ft.CircleAvatar(
                        content=ft.Text(name_hex[0].upper(), size=10),
                        radius=12, bgcolor=s.C['primary']),
                    ft.Column([
                        ft.Text(name_hex, size=12, color=s.C['text'],
                                weight=ft.FontWeight.BOLD),
                        ft.Text(route_txt, size=10, color=s.C['text2']),
                    ], spacing=1, expand=True),
                ], spacing=8)
            )

    if not peer_rows:
        peer_rows.append(ft.Text('No active peers', size=12,
                                 color=s.C['text2']))

    # ── Stats ─────────────────────────────────────────
    stats_row = ft.Row([
        ft.Column([
            ft.Text(f"TX: {stats['tx']}", size=11, color=s.C['text']),
            ft.Text(f"{stats['tx_bytes'] / 1024:.1f} KB", size=10,
                    color=s.C['text2']),
        ], spacing=1),
        ft.Column([
            ft.Text(f"RX: {stats['rx']}", size=11, color=s.C['text']),
            ft.Text(f"{stats['rx_bytes'] / 1024:.1f} KB", size=10,
                    color=s.C['text2']),
        ], spacing=1),
        ft.Column([
            ft.Text(f"DTN: {stats['dtn_store']}", size=11,
                    color=s.C['text']),
            ft.Text('bundles stored', size=10, color=s.C['text2']),
        ], spacing=1),
        ft.Column([
            ft.Text(f"DHT: {stats['dht_nodes']}", size=11,
                    color=s.C['text']),
            ft.Text('nodes known', size=10, color=s.C['text2']),
        ], spacing=1),
    ], alignment=ft.MainAxisAlignment.SPACE_AROUND)

    dlg = ft.AlertDialog(
        title=ft.Text('⚡ Mesh Dashboard'),
        content=ft.Container(
            ft.Column([
                ft.Text('Transports', size=14,
                        weight=ft.FontWeight.BOLD, color=s.C['primary']),
                *transport_rows,
                ft.Divider(height=1),
                ft.Text('Traffic', size=14,
                        weight=ft.FontWeight.BOLD, color=s.C['primary']),
                stats_row,
                ft.Divider(height=1),
                ft.Text(f"Peers ({stats['active_peers']})", size=14,
                        weight=ft.FontWeight.BOLD, color=s.C['primary']),
                *peer_rows,
            ], scroll=ft.ScrollMode.AUTO, spacing=6, tight=True),
            width=420, height=500,
        ),
        actions=[
            ft.TextButton('Refresh', on_click=lambda e: (
                setattr(dlg, 'open', False),
                s.show_mesh_dashboard(e),
                s.page.update())),
            ft.TextButton('Close', on_click=lambda e: (
                setattr(dlg, 'open', False), s.page.update())),
        ],
    )
    s._dlg(dlg)
