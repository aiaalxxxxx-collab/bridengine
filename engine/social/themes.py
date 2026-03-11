"""
engine/social/themes.py — BOSS 32: Custom themes + wallpaper
"""

THEMES = {
    'dark': {
        'bg': '#0e0e1a', 'surface': '#1e1e34', 'primary': '#7c5ce7',
        'text': '#ffffff', 'self_bubble': '#7c5ce7', 'other_bubble': '#1e1e34',
    },
    'light': {
        'bg': '#ffffff', 'surface': '#f0f0f5', 'primary': '#5b4dc7',
        'text': '#1a1a2e', 'self_bubble': '#d4c9ff', 'other_bubble': '#e8e8f0',
    },
    'whatsapp': {
        'bg': '#0b141a', 'surface': '#1f2c33', 'primary': '#25D366',
        'text': '#e9edef', 'self_bubble': '#005c4b', 'other_bubble': '#1f2c33',
    },
    'telegram': {
        'bg': '#17212b', 'surface': '#1e2c3a', 'primary': '#0088CC',
        'text': '#ffffff', 'self_bubble': '#2b5278', 'other_bubble': '#182533',
    },
}

class ThemeManager:
    def __init__(self, db=None):
        self.db = db
        self.current = 'dark'
        self.wallpaper = None
        self.custom = {}

    def switch(self, name):
        if name not in THEMES and name != 'custom':
            raise ValueError(f"Unknown theme: {name}")
        self.current = name
        if self.db:
            self.db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('theme',?)", (name,))
        return self.get()

    def get(self):
        if self.current == 'custom':
            return self.custom
        return THEMES.get(self.current, THEMES['dark'])

    def set_custom(self, colors):
        required = {'bg','surface','primary','text','self_bubble','other_bubble'}
        if not required.issubset(colors.keys()):
            raise ValueError(f"Need: {required}")
        self.custom = colors
        self.current = 'custom'

    def set_wallpaper(self, path):
        self.wallpaper = path

    @property
    def available(self):
        return list(THEMES.keys()) + (['custom'] if self.custom else [])