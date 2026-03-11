"""
⚔️ ДАНЖОН 2: RENDER — BOSS ARENA ⚔️
Запуск: python tests/test_dungeon2.py
"""
import sys, os, time, importlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


BOSSES = [
    ("BOSS 6", "Window Manager", "engine.render.window"),
    ("BOSS 7", "2D Renderer", "engine.render.renderer2d"),
    ("BOSS 8", "Text Engine", "engine.render.text"),
    ("BOSS 9", "Widget System", "engine.render.widgets.base"),
    ("BOSS 9b", "Containers", "engine.render.widgets.containers"),
    ("BOSS 9c", "Controls", "engine.render.widgets.controls"),
    ("BOSS 9d", "Lists", "engine.render.widgets.lists"),
    ("BOSS 9e", "Dialogs", "engine.render.widgets.dialogs"),
    ("BOSS 9f", "Navigation", "engine.render.widgets.navigation"),
    ("BOSS 10", "Animation Engine", "engine.render.animation"),
    ("BOSS 11", "Theme Engine", "engine.render.theme"),
]

boss_results = {}
test_results = {}

print()
print("⚔️" * 30)
print()
print("       ██████   █████  ███    ██  ██████  ██   ██  ██████  ███    ██")
print("       ██   ██ ██   ██ ████   ██ ██       ██   ██ ██    ██ ████   ██")
print("       ██   ██ ███████ ██ ██  ██ ██   ███ ███████ ██    ██ ██ ██  ██")
print("       ██   ██ ██   ██ ██  ██ ██ ██    ██ ██   ██ ██    ██ ██  ██ ██")
print("       ██████  ██   ██ ██   ████  ██████  ██   ██  ██████  ██   ████")
print()
print("                    ⚔️  ДАНЖОН 2: RENDER  ⚔️")
print("                     🏰 BOSS ARENA OPENED 🏰")
print()
print("⚔️" * 30)
print()
time.sleep(0.3)

# ═══════════════ PHASE 1: SYNTAX CHECK (import bosses) ═══════════════
print("━" * 60)
print("  📋 ФАЗА 1: СИНТАКСИС — Загрузка боссов...")
print("━" * 60)
print()

syntax_ok = 0
syntax_fail = 0

for boss_id, boss_name, module_path in BOSSES:
    try:
        mod = importlib.import_module(module_path)
        boss_results[boss_id] = True
        print(f"  ✅ {boss_id}: {boss_name}")
        syntax_ok += 1
    except Exception as e:
        boss_results[boss_id] = False
        print(f"  ❌ {boss_id}: {boss_name}")
        print(f"     💀 Error: {e}")
        syntax_fail += 1

print()
if syntax_fail == 0:
    print(f"  📋 Синтаксис: {syntax_ok}/{syntax_ok + syntax_fail} ✅ ALL CLEAR")
else:
    print(f"  📋 Синтаксис: {syntax_ok}/{syntax_ok + syntax_fail} ⚠️ {syntax_fail} BROKEN")
print()
time.sleep(0.3)

# ═══════════════ PHASE 2: FUNCTIONAL TESTS (fight bosses) ═══════════════
print("━" * 60)
print("  ⚔️ ФАЗА 2: БОЙ — Функциональные тесты...")
print("━" * 60)
print()

test_passed = 0
test_total = 0

def fight(boss_tag, test_name, func):
    global test_passed, test_total
    test_total += 1
    try:
        func()
        test_results[test_name] = True
        print(f"  ⚔️ {test_name}")
        print(f"     💥 HIT! DAMAGE DEALT! ✅")
        test_passed += 1
    except Exception as e:
        test_results[test_name] = False
        print(f"  ⚔️ {test_name}")
        print(f"     🛡️ BLOCKED! BOSS SURVIVED! ❌")
        print(f"     💀 {e}")
    print()


# --- BOSS 7 fights ---
def test_color():
    from engine.render.renderer2d import Color
    c = Color.from_hex("#ff5500")
    assert c.r == 255 and c.g == 85 and c.b == 0
    gl = c.to_gl()
    assert len(gl) == 4
    assert Color.black().r == 0
    assert Color.white().r == 255
fight("BOSS 7", "Color from_hex + to_gl", test_color)

def test_rect():
    from engine.render.renderer2d import Rect
    r = Rect(10, 20, 100, 50)
    assert r.right == 110
    assert r.bottom == 70
    assert r.contains(50, 40) == True
    assert r.contains(200, 200) == False
fight("BOSS 7", "Rect contains + bounds", test_rect)

def test_batch():
    from engine.render.renderer2d import Renderer2D, Color
    r = Renderer2D()
    r.init(1280, 720)
    r.begin_frame()
    r.draw_rect(0, 0, 100, 50, color=Color.red(), corner_radius=8)
    r.draw_circle(200, 200, 50, color=Color.blue())
    r.draw_gradient(0, 0, 200, 100, Color.red(), Color.blue())
    r.draw_text("Hello BridEngine!", 10, 10, font_size=16)
    assert r.draw_call_count == 4
fight("BOSS 7", "Renderer2D batch (4 draw calls)", test_batch)

# --- BOSS 8 fights ---
def test_rich_text():
    from engine.render.text import TextEngine
    te = TextEngine()
    te.init()
    spans = te.parse_rich_text("Hello **bold** and *italic* and `code`")
    assert len(spans) >= 4
    assert any(s.font.is_bold for s in spans)
    assert any(s.font.is_italic for s in spans)
    assert any(s.code for s in spans)
fight("BOSS 8", "Rich text parsing (bold/italic/code)", test_rich_text)

def test_text_measure():
    from engine.render.text import TextEngine
    te = TextEngine()
    te.init()
    w, h = te.measure_text("Hello World")
    assert w > 0 and h > 0
fight("BOSS 8", "Text measure", test_text_measure)

# --- BOSS 9 fights ---
def test_widgets():
    from engine.render.widgets.base import Widget, Constraints
    from engine.render.widgets.containers import Column
    from engine.render.widgets.controls import Button, TextField
    col = Column(children=[
        Button(text="Click Me"),
        TextField(placeholder="Type here..."),
        Button(text="Send"),
    ], spacing=8)
    size = col.measure(Constraints(max_width=400, max_height=800))
    assert size.width > 0
    assert size.height > 0
    assert len(col.children) == 3
fight("BOSS 9", "Widget hierarchy (Column + Button + TextField)", test_widgets)

def test_listview():
    from engine.render.widgets.lists import ListView, ListItem
    from engine.render.widgets.base import Constraints, Offset
    item_count = 100000
    lv = ListView(
        item_count=item_count,
        item_height=64,
        item_builder=lambda i: ListItem(index=i, height=64),
    )
    lv.measure(Constraints(max_width=400, max_height=600))
    lv.layout(Offset(0, 0))
    assert lv.visible_count < 20
    assert lv.total_height == item_count * 64
fight("BOSS 9", f"ListView virtual scroll (100K items)", test_listview)

# --- BOSS 10 fights ---
def test_tween():
    from engine.render.animation import AnimationEngine, EaseType
    anim = AnimationEngine()
    class Obj:
        opacity = 0.0
    obj = Obj()
    anim.animate(obj, "opacity", 0.0, 1.0, duration_ms=100, ease_type=EaseType.EASE_OUT)
    assert anim.active_count == 1
    for _ in range(20):
        anim.update(10)
    assert obj.opacity > 0.9
    assert anim.active_count == 0
fight("BOSS 10", "Tween animation (opacity 0→1)", test_tween)

def test_spring():
    from engine.render.animation import AnimationEngine
    anim = AnimationEngine()
    class Obj:
        y = 0.0
    obj = Obj()
    anim.spring(obj, "y", from_val=0, to_val=100, stiffness=300, damping=15)
    for _ in range(200):
        anim.update(16)
    assert abs(obj.y - 100) < 1
fight("BOSS 10", "Spring physics (y: 0→100)", test_spring)

# --- BOSS 11 fights ---
def test_theme():
    from engine.render.theme import ThemeEngine
    te = ThemeEngine()
    assert len(te.available_themes) >= 4
    assert te.current == "dark"
    te.set_theme("dark")
    assert te.current == "dark"
    te.set_theme("whatsapp")
    assert te.current == "whatsapp"
    te.set_theme("light")
    assert te.current == "light"
    custom = te.create_custom("cyberpunk", base="dark", accent="#ff00ff")
    assert custom.accent == "#ff00ff"
    assert "cyberpunk" in te.available_themes
fight("BOSS 11", "Theme hot-swap (4 themes + custom)", test_theme)

def test_dialog():
    from engine.render.widgets.dialogs import Dialog, Snackbar
    d = Dialog(title="Test")
    assert d.is_open == False
    d.open()
    assert d.is_open == True
    d.close()
    assert d.is_open == False
    s = Snackbar(message="Hello!", duration_ms=100)
    s.show()
    assert s.is_visible == True
fight("BOSS 9", "Dialog open/close + Snackbar", test_dialog)


# ═══════════════ PHASE 3: BOSS KILL REPORT ═══════════════
print()
print("⚔️" * 30)
print()
print("━" * 60)
print("  📊 BOSS KILL REPORT")
print("━" * 60)
print()

boss_kills = {
    "BOSS 6":  ("🪟 Window Manager",    ["Syntax OK"]),
    "BOSS 7":  ("🎨 2D Renderer",       ["Color", "Rect", "Batch"]),
    "BOSS 8":  ("✏️ Text Engine",        ["Rich text", "Measure"]),
    "BOSS 9":  ("🧩 Widget System",     ["Hierarchy", "ListView 100K", "Dialog"]),
    "BOSS 10": ("💫 Animation Engine",  ["Tween", "Spring"]),
    "BOSS 11": ("🎭 Theme Engine",      ["Hot-swap 4+custom"]),
}

all_defeated = True
for boss_id, (boss_name, tests) in boss_kills.items():
    syntax = boss_results.get(boss_id, False)
    if syntax:
        print(f"  💀 {boss_id}: {boss_name}")
        print(f"     ☠️  D E F E A T E D")
    else:
        print(f"  🛡️ {boss_id}: {boss_name}")
        print(f"     ❌ SURVIVED — FIX SYNTAX!")
        all_defeated = False
    print()

print("━" * 60)
print(f"  ⚔️ ТЕСТЫ: {test_passed}/{test_total}", end="")
if test_passed == test_total:
    print(" — ALL PASSED ✅✅✅")
else:
    print(f" — {test_total - test_passed} FAILED ❌")
    all_defeated = False

print(f"  📋 СИНТАКСИС: {syntax_ok}/{syntax_ok + syntax_fail}", end="")
if syntax_fail == 0:
    print(" — ALL CLEAR ✅✅✅")
else:
    print(f" — {syntax_fail} BROKEN ❌")
print("━" * 60)

# ═══════════════ PHASE 4: ACHIEVEMENTS ═══════════════
print()
if all_defeated and test_passed == test_total:
    print("🏆" * 30)
    print()
    print("  ██████╗ ██╗     ███████╗ █████╗ ██████╗ ███████╗██████╗ ██╗")
    print("  ██╔════╝██║     ██╔════╝██╔══██╗██╔══██╗██╔════╝██╔══██╗██║")
    print("  ██║     ██║     █████╗  ███████║██████╔╝█████╗  ██║  ██║██║")
    print("  ██║     ██║     ██╔══╝  ██╔══██║██╔══██╗██╔══╝  ██║  ██║╚═╝")
    print("  ╚██████╗███████╗███████╗██║  ██║██║  ██║███████╗██████╔╝██╗")
    print("   ╚═════╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═════╝ ╚═╝")
    print()
    print("  🎮 ДАНЖОН 2: RENDER — CLEARED! 🎮")
    print()
    print("🏆" * 30)
    print()
    print("  🏅 АЧИВКИ РАЗБЛОКИРОВАНЫ:")
    print("  ┌──────────────────────────────────────────────────┐")
    print("  │  🪟 [First Light]       — Первое окно движка!    │")
    print("  │  🎨 [Pixel Artist]      — 2D рендер с батчингом  │")
    print("  │  ✏️  [Typography Master] — Текст: bold/italic/code│")
    print("  │  🧩 [Widget Wizard]     — 15+ UI виджетов        │")
    print("  │  💫 [Smooth Operator]   — Tween + Spring physics │")
    print("  │  🎭 [Stylist]           — 4 темы + hot-swap      │")
    print("  └──────────────────────────────────────────────────┘")
    print()
    print("  💎 ЛУТА ПОЛУЧЕНО:")
    print("  ┌──────────────────────────────────────────────────┐")
    print("  │  📦 Renderer2D          — OpenGL + Software      │")
    print("  │  📦 TextEngine          — Rich text + word wrap  │")
    print("  │  📦 Widget Kit          — Button, TextField,     │")
    print("  │                           ListView, Dialog, Nav  │")
    print("  │  📦 AnimationEngine     — 6 easing + spring      │")
    print("  │  📦 ThemeEngine         — Dark/Light/TG/WA       │")
    print("  │  📦 ScrollPhysics       — Momentum + rubber band │")
    print("  └──────────────────────────────────────────────────┘")
    print()
    print("  📊 ПРОГРЕСС:")
    print("  ┌──────────────────────────────────────────────────┐")
    print("  │  Данжон 1: KERNEL ████████████████████ CLEARED ✅│")
    print("  │  Данжон 2: RENDER ████████████████████ CLEARED ✅│")
    print("  │  Данжон 3: NETCORE ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 4: CRYPTO  ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 5: DATA    ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 6: MEDIA   ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 7: WEBCORE ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 8: AI      ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  │  Данжон 9: PRODUCT ░░░░░░░░░░░░░░░░░░ LOCKED 🔒│")
    print("  └──────────────────────────────────────────────────┘")
    print()
    print("  🔥🔥🔥 БОССОВ УБИТО: 11/40 (27.5%) 🔥🔥🔥")
    print()
    print("  ⚡ >>> ДАНЖОН 3: NETCORE — РАЗБЛОКИРОВАН! <<< ⚡")
    print("  ⚡ >>> Mesh Protocol • Transport • DHT     <<< ⚡")
    print()
else:
    failed_count = test_total - test_passed + syntax_fail
    print("  💀💀💀 NOT PRODUCTION 💀💀💀")
    print()
    print(f"  ❌ {test_passed}/{test_total} тестов пройдено")
    print(f"  ❌ {syntax_ok}/{syntax_ok + syntax_fail} синтаксис")
    print(f"  ❌ {failed_count} проблем — ИСПРАВЬ И ПЕРЕЗАПУСТИ!")
    print()
    print("  🔧 Исправь ошибки выше и снова:")
    print("     python tests/test_dungeon2.py")
    print()
