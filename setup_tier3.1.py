#!/usr/bin/env python3
"""
Tier 3 Setup — копирует файлы из Загрузок в bridengine
Запусти из bridengine: python setup_tier3.py
"""
import os, shutil, glob

# Где искать скачанные файлы
DOWNLOADS = os.path.expanduser("~/Downloads")

FILE_MAP = {
    "deniable.py":     "engine/privacy/deniable.py",
    "decoy.py":        "engine/net/decoy.py",
    "screenshield.py": "engine/privacy/screenshield.py",
    "gesture.py":      "engine/safety/gesture.py",
    "spoofer.py":      "engine/privacy/spoofer.py",
    "warrant.py":      "engine/safety/warrant.py",
    "ceremony.py":     "engine/crypto/ceremony.py",
    "splitkey.py":     "engine/identity/splitkey.py",
    "airgap.py":       "engine/net/airgap.py",
    "hwkey.py":        "engine/identity/hwkey.py",
    "install_tier3.py": "install_tier3.py",
    "test_tier3.py":   "test_tier3.py",
}

print("=" * 55)
print("  TIER 3 SETUP — Downloads → bridengine")
print("=" * 55)

moved = 0
for name, dst in FILE_MAP.items():
    # Ищем: сначала в Downloads, потом тут, потом уже на месте
    candidates = glob.glob(os.path.join(DOWNLOADS, name)) + \
                 glob.glob(os.path.join(DOWNLOADS, name.replace(".py", " *.py"))) + \
                 glob.glob(os.path.join(DOWNLOADS, name.replace(".py", "(1).py")))

    src = None
    if candidates:
        src = max(candidates, key=os.path.getmtime)  # самый свежий
    elif os.path.exists(name):
        src = name

    if os.path.exists(dst) and os.path.getsize(dst) > 100:
        print(f"  [OK] {dst}")
        moved += 1
    elif src:
        os.makedirs(os.path.dirname(dst) if os.path.dirname(dst) else ".", exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  [COPIED] {os.path.basename(src)} -> {dst} ({os.path.getsize(dst):,}B)")
        moved += 1
    else:
        print(f"  [MISSING] {name} — not found in {DOWNLOADS}")

print(f"\n  {moved}/{len(FILE_MAP)} files ready")
if moved == len(FILE_MAP):
    print("  \U0001f525 ALL SET! Now run:")
    print("    python install_tier3.py")
    print("    python test_tier3.py")
print("=" * 55)