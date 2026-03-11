#!/usr/bin/env python3
"""Tier 4 Setup — Downloads → bridengine"""
import os, shutil, glob
DOWNLOADS = os.path.expanduser("~/Downloads")
FILE_MAP = {
    "onion.py":          "engine/net/onion.py",
    "voice.py":          "engine/media/voice.py",
    "video.py":          "engine/media/video.py",
    "dtn_store.py":      "engine/net/dtn_store.py",
    "torrent.py":        "engine/net/torrent.py",
    "maps.py":           "engine/data/maps.py",
    "wiki.py":           "engine/data/wiki.py",
    "emergency.py":      "engine/net/emergency.py",
    "signal_map.py":     "engine/net/signal_map.py",
    "relay_rewards.py":  "engine/net/relay_rewards.py",
    "test_tier4.py":     "test_tier4.py",
}
print("=" * 55)
print("  TIER 4 SETUP — Downloads → bridengine")
print("=" * 55)
# Create __init__.py for new packages
for pkg in ["engine/media", "engine/data"]:
    os.makedirs(pkg, exist_ok=True)
    init = os.path.join(pkg, "__init__.py")
    if not os.path.exists(init):
        open(init, 'w').close()
        print(f"  [INIT] {init}")

moved = 0
for name, dst in FILE_MAP.items():
    candidates = glob.glob(os.path.join(DOWNLOADS, name)) + \
                 glob.glob(os.path.join(DOWNLOADS, name.replace(".py", " *.py"))) + \
                 glob.glob(os.path.join(DOWNLOADS, name.replace(".py", "(1).py")))
    src = max(candidates, key=os.path.getmtime) if candidates else (name if os.path.exists(name) else None)
    if os.path.exists(dst) and os.path.getsize(dst) > 100:
        print(f"  [OK] {dst}"); moved += 1
    elif src:
        os.makedirs(os.path.dirname(dst) if os.path.dirname(dst) else ".", exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  [COPIED] {os.path.basename(src)} -> {dst} ({os.path.getsize(dst):,}B)"); moved += 1
    else:
        print(f"  [MISSING] {name}")
print(f"\n  {moved}/{len(FILE_MAP)} files ready")
if moved == len(FILE_MAP):
    print("  \U0001f525 ALL SET! Run: python test_tier4.py")
print("=" * 55)
