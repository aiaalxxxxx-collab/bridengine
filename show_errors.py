"""Show syntax errors with context — run from project root."""
import sys, os

broken = [
    r"engine\ai\assistant.py",
    r"engine\ai\compose.py",
    r"engine\ai\summary.py",
    r"engine\bots\commands.py",
    r"engine\chat\selection.py",
    r"engine\crypto\x3dh.py",
    r"engine\net\dht_engine.py",
    r"engine\web\patch_dungeon7.py",
    r"engine\net\test_boss12_16.py",
]

for fp in broken:
    fp = fp.replace("\\", os.sep)
    print(f"\n{'='*60}")
    print(f"FILE: {fp}")
    print(f"{'='*60}")

    if not os.path.exists(fp):
        print("  FILE NOT FOUND")
        continue

    size = os.path.getsize(fp)
    print(f"  Size: {size} bytes")

    with open(fp, "rb") as f:
        raw = f.read()
    if b"\x00" in raw:
        print(f"  *** CONTAINS NULL BYTES — corrupted file ***")
        print(f"  First 200 bytes (repr): {repr(raw[:200])}")
        continue

    try:
        compile(raw, fp, "exec")
        print("  Actually compiles OK now?")
    except SyntaxError as e:
        print(f"  ERROR: {e.msg} at line {e.lineno}")
        lines = raw.decode("utf-8", errors="replace").split("\n")
        start = max(0, (e.lineno or 1) - 4)
        end = min(len(lines), (e.lineno or 1) + 3)
        for i in range(start, end):
            marker = " >>>" if i == (e.lineno or 1) - 1 else "    "
            print(f"  {marker} {i+1:4d} | {lines[i]}")

print(f"\n{'='*60}")
print("Done. Copy this output and send it back.")
print(f"{'='*60}")
