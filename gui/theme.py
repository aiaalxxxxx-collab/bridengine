"""BridNet — Design Tokens v2.0"""
import flet as ft

COLORS = {
    "bg_deep":       "#0d0d15",
    "bg_sidebar":    "#12121e",
    "bg_main":       "#16162a",
    "bg_surface":    "#1e1e34",
    "bg_hover":      "#262645",
    "bg_active":     "#2c2c50",
    "accent":        "#7c5ce7",
    "accent_light":  "#a29bfe",
    "accent_glow":   "#7c5ce730",
    "accent_dark":   "#5a45b5",
    "text_primary":  "#f0f0f5",
    "text_secondary":"#8888a8",
    "text_muted":    "#555570",
    "online":        "#2ed573",
    "idle":          "#ffa502",
    "offline":       "#555570",
    "bubble_self":   "#7c5ce7",
    "bubble_other":  "#1e1e34",
    "bubble_reply":  "#262645",
    "bubble_self_text": "#ffffff",
    "bubble_other_text": "#f0f0f5",
    "danger":        "#ff4757",
    "divider":       "#ffffff06",
}

FONTS = {
    "app_title": {"size": 18, "weight": ft.FontWeight.BOLD},
    "h1":        {"size": 16, "weight": ft.FontWeight.W_600},
    "h2":        {"size": 15, "weight": ft.FontWeight.W_600},
    "body":      {"size": 15, "weight": ft.FontWeight.NORMAL},
    "caption":   {"size": 13, "weight": ft.FontWeight.NORMAL},
    "tiny":      {"size": 11, "weight": ft.FontWeight.NORMAL},
    "badge":     {"size": 11, "weight": ft.FontWeight.BOLD},
    "tab":       {"size": 13, "weight": ft.FontWeight.W_500},
}

ANIM_HOVER  = ft.Animation(150, ft.AnimationCurve.EASE_OUT)
ANIM_ACTIVE = ft.Animation(100, ft.AnimationCurve.EASE_IN)
ANIM_SLIDE  = ft.Animation(200, ft.AnimationCurve.EASE_OUT)
ANIM_FADE   = ft.Animation(200, ft.AnimationCurve.EASE_IN_OUT)

TRANSPORT_ICONS = {
    "wifi": ft.Icons.WIFI,
    "ble": ft.Icons.BLUETOOTH,
    "tcp": ft.Icons.CABLE,
    "lora": ft.Icons.CELL_TOWER,
    "tor": ft.Icons.SHIELD,
    "dtn": ft.Icons.CLOUD_QUEUE,
}

def text(content, style="body", color=None, max_lines=None, overflow=None):
    f = FONTS[style]
    return ft.Text(
        content, size=f["size"], weight=f["weight"],
        color=color or COLORS["text_primary"],
        max_lines=max_lines, overflow=overflow,
    )
