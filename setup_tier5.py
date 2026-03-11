#!/usr/bin/env python3
"""Tier 5 Setup — Downloads → bridengine"""
import os, shutil, glob
DOWNLOADS = os.path.expanduser("~/Downloads")
FILE_MAP = {
    "bridcoin.py":       "engine/wallet/bridcoin.py",
    "disappearing.py":   "engine/chat/disappearing.py",
    "polls.py":          "engine/chat/polls.py",
    "profiles.py":       "engine/identity/profiles.py",
    "groups.py":          "engine/chat/groups.py",
    "reactions.py":      "engine/chat/reactions.py",
    "fileshare.py":      "engine/chat/fileshare.py",
    "search.py":         "engine/chat/search.py",
    "notifications.py":  "engine/chat/notifications.py",
    "backup.py":         "engine/chat/backup.py",
    "test_tier5.py":     "test_tier5.py",
}
print("=" * 55)
print("  TIER 5 SETUP — Downloads → bridengine")
print("=" * 55)
for pkg in ["engine/wallet", "engine/chat"]:
    os.makedirs(pkg, exist_ok=True)
    init = os.path.join(pkg, "__init__.py")
    if not os.path.exists(init):
        open(init, 'w').close(); print(f"  [INIT] {init}")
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
if moved == len(FILE_MAP): print("  \U0001f525 ALL SET! Run: python test_tier5.py")
print("=" * 55)
