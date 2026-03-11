"""
BridEngine Full Verification Script
Запусти из корня проекта: python verify_bridengine.py

Проверяет:
  1. Все .py файлы на синтаксис (py_compile)
  2. Все import/from на существование модулей
  3. Дубли файлов
  4. Пустые файлы
  5. sdl2_backend ↔ sdl2_renderer связка
"""
import os, sys, py_compile, ast, importlib

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

# ═══════ STATS ═══════
total = 0
ok = 0
errors = []
warnings = []

# ═══════ 1. Найти все .py ═══════
py_files = []
for dirpath, dirs, fnames in os.walk("."):
    # skip __pycache__, .git, venv
    dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", "venv", ".venv", "node_modules")]
    for f in fnames:
        if f.endswith(".py"):
            py_files.append(os.path.join(dirpath, f))

py_files.sort()
print(f"{'='*60}")
print(f"🔍 BridEngine Verification")
print(f"{'='*60}")
print(f"Найдено .py файлов: {len(py_files)}\n")

# ═══════ 2. Синтаксис ═══════
print("── 1/5 СИНТАКСИС (py_compile) ──")
syntax_ok = 0
syntax_err = 0
for fp in py_files:
    try:
        py_compile.compile(fp, doraise=True)
        syntax_ok += 1
    except py_compile.PyCompileError as e:
        syntax_err += 1
        msg = str(e).split("\n")[0]
        errors.append(("SYNTAX", fp, msg))
        print(f"  ❌ {fp}")
        print(f"     {msg}")
if syntax_err == 0:
    print(f"  ✅ {syntax_ok}/{len(py_files)} OK")
else:
    print(f"  ❌ {syntax_err} ошибок из {len(py_files)}")

# ═══════ 3. Импорты ═══════
print("\n── 2/5 ИМПОРТЫ (AST) ──")

# build module map from actual files
real_modules = set()
for fp in py_files:
    rel = fp.replace("\\", "/").lstrip("./")
    if rel.endswith(".py"):
        mod = rel.replace("/", ".")[:-3]
        real_modules.add(mod)
        parts = mod.split(".")
        for i in range(1, len(parts)):
            real_modules.add(".".join(parts[:i]))

STDLIB_TOP = {
    "os","sys","time","math","hashlib","hmac","struct","uuid","logging",
    "json","secrets","shutil","heapq","random","typing","enum","ctypes",
    "dataclasses","abc","io","threading","asyncio","collections","functools",
    "sqlite3","unittest","tempfile","zipfile","subprocess","re","copy",
    "pathlib","contextlib","traceback","socket","select","http","urllib",
    "base64","binascii","array","queue","signal","platform","getpass",
    "textwrap","string","operator","itertools","inspect","weakref",
    "configparser","argparse","csv","datetime","calendar","locale",
    "pprint","dis","gc","pickle","shelve","dbm","xml","html",
    "email","mimetypes","multiprocessing","concurrent",
}
THIRDPARTY = {
    "sdl2","PIL","opuslib","cryptography","nacl","pydantic",
    "fastapi","uvicorn","requests","aiohttp","websockets",
    "zeroconf","bleak","serial","socks","stem","flet",
    "pillow","numpy","scipy","torch","whisper","ollama",
}

import_errors = 0
for fp in py_files:
    try:
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            tree = ast.parse(f.read(), filename=fp)
    except SyntaxError:
        continue
    for node in ast.walk(tree):
        mod = None
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
        if not mod:
            continue
        top = mod.split(".")[0]
        if top in STDLIB_TOP or top in THIRDPARTY:
            continue
        if top.startswith("_"):
            continue
        if top in ("engine","gui","tests","build","scripts"):
            if mod not in real_modules:
                import_errors += 1
                errors.append(("IMPORT", fp, f"{mod} — не найден"))
                print(f"  💀 [{fp}] → {mod}")

if import_errors == 0:
    print(f"  ✅ Все внутренние импорты валидны")
else:
    print(f"  ❌ {import_errors} битых импортов")

# ═══════ 4. Пустые файлы ═══════
print("\n── 3/5 ПУСТЫЕ ФАЙЛЫ ──")
empty_count = 0
for fp in py_files:
    size = os.path.getsize(fp)
    if size < 10:
        empty_count += 1
        warnings.append(("EMPTY", fp, f"{size} bytes"))
        print(f"  ⚠️ {fp} ({size} bytes)")
if empty_count == 0:
    print(f"  ✅ Нет пустых файлов")

# ═══════ 5. Дубли ═══════
print("\n── 4/5 ДУБЛИ ──")
from collections import Counter
basenames = [os.path.basename(fp) for fp in py_files]
dupes = {k: v for k, v in Counter(basenames).items() if v > 1 and k != "__init__.py"}
if dupes:
    for name, count in sorted(dupes.items()):
        paths = [fp for fp in py_files if os.path.basename(fp) == name]
        warnings.append(("DUPE", name, f"{count}x"))
        print(f"  ⚠️ {name} × {count}:")
        for p in paths:
            print(f"     {p}")
else:
    print(f"  ✅ Нет дублей")

# ═══════ 6. sdl2_backend ↔ sdl2_renderer ═══════
print("\n── 5/5 SDL2 СВЯЗКА ──")
has_renderer = any("sdl2_renderer.py" in fp for fp in py_files)
has_backend = any("sdl2_backend.py" in fp for fp in py_files)
print(f"  sdl2_renderer.py: {'✅' if has_renderer else '❌ НЕТ'}")
print(f"  sdl2_backend.py:  {'✅' if has_backend else '❌ НЕТ'}")
if has_renderer and has_backend:
    print(f"  ✅ Мост OOP ↔ процедурный API на месте")
elif has_renderer and not has_backend:
    print(f"  ⚠️ sdl2_backend.py отсутствует — GUI экраны не запустятся!")

# ═══════ ИТОГО ═══════
print(f"\n{'='*60}")
print(f"📊 ИТОГО")
print(f"{'='*60}")
print(f"  Файлов:        {len(py_files)}")
print(f"  Синтаксис:     {'✅' if syntax_err == 0 else '❌'} ({syntax_err} ошибок)")
print(f"  Импорты:       {'✅' if import_errors == 0 else '❌'} ({import_errors} битых)")
print(f"  Пустые:        {'✅' if empty_count == 0 else '⚠️'} ({empty_count})")
print(f"  Дубли:         {'✅' if not dupes else '⚠️'} ({len(dupes)})")
total_errors = syntax_err + import_errors
total_warnings = empty_count + len(dupes)
print(f"{'='*60}")
if total_errors == 0 and total_warnings == 0:
    print(f"🏆 ПРОЕКТ ЧИСТЫЙ — 0 ошибок, 0 предупреждений")
elif total_errors == 0:
    print(f"✅ 0 ошибок, {total_warnings} предупреждений")
else:
    print(f"❌ {total_errors} ошибок, {total_warnings} предупреждений — НУЖЕН ФИКС")
print(f"{'='*60}")

sys.exit(1 if total_errors > 0 else 0)
