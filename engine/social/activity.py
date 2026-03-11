"""
engine/social/activity.py — BOSS 52-53: Discord-style Activity Status + Presence UI
"""
import struct, time

KNOWN_APPS = {
    'minecraft': ('Minecraft', 'playing'),
    'javaw': ('Minecraft', 'playing'),
    'cs2': ('Counter-Strike 2', 'playing'),
    'valorant': ('VALORANT', 'playing'),
    'dota2': ('Dota 2', 'playing'),
    'roblox': ('Roblox', 'playing'),
    'fortnite': ('Fortnite', 'playing'),
    'spotify': ('Spotify', 'listening'),
    'vlc': ('VLC', 'watching'),
    'code': ('VS Code', 'coding'),
    'pycharm': ('PyCharm', 'coding'),
}

STATUS = {0: 'offline', 1: 'online', 2: 'idle', 3: 'dnd'}
ACTIVITY = {0: 'none', 1: 'playing', 2: 'listening', 3: 'watching', 4: 'coding'}
ACTIVITY_REV = {v: k for k, v in ACTIVITY.items()}
T_PRESENCE = 120

class ActivityDetector:
    IDLE_THRESHOLD = 300  # 5 min

    def detect(self):
        apps = self._scan_processes()
        for proc_name, (label, act_type) in KNOWN_APPS.items():
            if proc_name in apps:
                title = apps[proc_name]
                text = f"{label}" if not title else f"{label} — {title}"
                return {'status': 1, 'activity': ACTIVITY_REV.get(act_type, 0),
                        'text': text[:63]}
        if self._is_idle():
            return {'status': 2, 'activity': 0, 'text': ''}
        return {'status': 1, 'activity': 0, 'text': ''}

    def _scan_processes(self):
        result = {}
        try:
            import psutil
            for proc in psutil.process_iter(['name', 'cmdline']):
                name = (proc.info['name'] or '').lower().replace('.exe', '')
                result[name] = ''
                # try to get window title
                try:
                    cmd = proc.info.get('cmdline') or []
                    if cmd and len(cmd) > 1:
                        result[name] = cmd[-1][:63]
                except Exception:
                    pass
        except ImportError:
            pass
        return result

    def _is_idle(self):
        try:
            import ctypes
            class LASTINPUTINFO(ctypes.Structure):
                _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]
            lii = LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
            ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
            millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
            return millis / 1000 > self.IDLE_THRESHOLD
        except Exception:
            return False


def presence_enc(status, activity, text=''):
    text_bytes = text.encode('utf-8')[:63]
    return struct.pack('!BBIb', status, activity, int(time.time()), len(text_bytes)) + text_bytes

def presence_dec(data):
    status, activity, since, tlen = struct.unpack('!BBIb', data[:7])
    text = data[7:7+tlen].decode('utf-8', errors='replace')
    return status, activity, text, since