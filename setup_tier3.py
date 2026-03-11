#!/usr/bin/env python3
"""
Раскладывает файлы Tier 3 по папкам.
Кинь этот файл в bridengine/ рядом со скачанными .py файлами.
Запусти: python setup_tier3.py
"""
import os, shutil

# Маппинг: имя файла → путь назначения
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
}

print("=" * 50)
print("  TIER 3 — SETUP")
print("=" * 50)

moved = 0
for src_name, dst_path in FILE_MAP.items():
    # Ищем файл в текущей папке
    if os.path.exists(src_name):
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        shutil.copy2(src_name, dst_path)
        sz = os.path.getsize(dst_path)
        print(f"  ✅ {src_name:20s} → {dst_path} ({sz:,}B)")
        moved += 1
    elif os.path.exists(dst_path):
        print(f"  ⏭️  {dst_path} — already in place")
        moved += 1
    else:
        print(f"  ❌ {src_name} — NOT FOUND!")

print(f"\n  {moved}/{len(FILE_MAP)} files placed")
if moved == len(FILE_MAP):
    print("  🔥 Ready! Run: python test_tier3.py")
print("=" * 50)