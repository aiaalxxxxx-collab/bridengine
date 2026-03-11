#!/usr/bin/env python3
"""Tier 8 Setup"""
import os
print("=" * 55)
print("  TIER 8 SETUP — CRYPTO & WEB3")
print("=" * 55)
os.makedirs("engine/storage", exist_ok=True)
init = "engine/storage/__init__.py"
if not os.path.exists(init):
    open(init, 'w').close(); print(f"  [INIT] {init}")
files = [
    "engine/storage/tip_button.py", "engine/storage/escrow.py",
    "engine/storage/lightning.py", "engine/storage/defi.py",
    "engine/storage/revenue.py", "engine/storage/subscriptions.py",
    "engine/storage/bounty.py", "engine/storage/addressbook.py",
    "engine/storage/gas_optimizer.py", "engine/storage/crosschain.py",
    "test_tier8.py",
]
ok = sum(1 for f in files if os.path.exists(f) and os.path.getsize(f) > 100)
for f in files:
    sz = os.path.getsize(f) if os.path.exists(f) else 0
    print(f"  [{'OK' if sz > 100 else 'MISSING'}] {f} ({sz:,}B)")
print(f"\n  {ok}/{len(files)} ready")
if ok == len(files): print("  \U0001f525 Run: python test_tier8.py")
print("=" * 55)
