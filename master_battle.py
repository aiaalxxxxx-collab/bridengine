"""
╔══════════════════════════════════════════════════════════════════╗
║  ⚔️  THE FINAL FORGE — MASTER BATTLE SCRIPT                     ║
║  100 BOSSES across 15 ZONES                                     ║
║                                                                  ║
║  Run zone by zone:                                               ║
║    python zone1_wire.py      # Bosses 1-8   (Wire Core)         ║
║    python zone2_crypto.py    # Bosses 9-14  (Crypto Real)       ║
║    python zone3_mesh.py      # Bosses 15-22 (Mesh Alive)        ║
║    python zone4_ui.py        # Bosses 23-30 (UI Forge)          ║
║    python zone5_chat.py      # Bosses 31-37 (Chat Core)         ║
║    python zone6_media.py     # Bosses 38-44 (Media Pipeline)    ║
║    python zone7_calls.py     # Bosses 45-49 (Calls Engine)      ║
║    python zone8_groups.py    # Bosses 50-55 (Group Fortress)    ║
║    python zone9_social.py    # Bosses 56-62 (Social Layer)      ║
║    python zone10_privacy.py  # Bosses 63-68 (Privacy Vault)     ║
║    python zone11_bots.py     # Bosses 69-74 (Bot Kingdom)       ║
║    python zone12_ai.py       # Bosses 75-80 (AI Nexus)          ║
║    python zone13_beyond.py   # Bosses 81-88 (Beyond Realm)      ║
║    python zone14_polish.py   # Bosses 89-95 (Polish Arena)      ║
║    python zone15_ship.py     # Bosses 96-100 (Ship It)          ║
║                                                                  ║
║  Or all at once:                                                 ║
║    python master_battle.py                                       ║
╚══════════════════════════════════════════════════════════════════╝
"""
import subprocess
import sys
import time

ZONES = [
    ("zone1_wire.py",    "I   WIRE CORE",     "1-8"),
    ("zone2_crypto.py",  "II  CRYPTO REAL",    "9-14"),
    ("zone3_mesh.py",    "III MESH ALIVE",     "15-22"),
    ("zone4_ui.py",      "IV  UI FORGE",       "23-30"),
    ("zone5_chat.py",    "V   CHAT CORE",      "31-37"),
    ("zone6_media.py",   "VI  MEDIA PIPELINE", "38-44"),
    ("zone7_calls.py",   "VII CALLS ENGINE",   "45-49"),
    ("zone8_groups.py",  "VIII GROUP FORTRESS", "50-55"),
    ("zone9_social.py",  "IX  SOCIAL LAYER",   "56-62"),
    ("zone10_privacy.py","X   PRIVACY VAULT",  "63-68"),
    ("zone11_bots.py",   "XI  BOT KINGDOM",    "69-74"),
    ("zone12_ai.py",     "XII AI NEXUS",       "75-80"),
    ("zone13_beyond.py", "XIII BEYOND REALM",  "81-88"),
    ("zone14_polish.py", "XIV POLISH ARENA",   "89-95"),
    ("zone15_ship.py",   "XV  SHIP IT",        "96-100"),
]

def main():
    print()
    print("╔" + "═" * 60 + "╗")
    print("║  ⚔️  THE FINAL FORGE — 100 BOSSES, 15 ZONES" + " " * 14 + "║")
    print("║  BridEngine → BridNet 1.0" + " " * 33 + "║")
    print("╚" + "═" * 60 + "╝")
    print()

    t0 = time.time()
    total_ok = 0
    total_fail = 0
    zone_results = []

    for script, zone_name, boss_range in ZONES:
        print(f"\n{'='*60}")
        print(f"  ZONE {zone_name} — Bosses {boss_range}")
        print(f"{'='*60}")

        try:
            result = subprocess.run(
                [sys.executable, script],
                capture_output=True, text=True, timeout=60
            )
            print(result.stdout)
            if result.stderr:
                print(result.stderr[:200])

            ok = result.stdout.count("DEFEATED")
            fail = result.stdout.count("SURVIVED")
            total_ok += ok
            total_fail += fail
            zone_results.append((zone_name, ok, fail))

        except FileNotFoundError:
            print(f"  ⚠️  {script} not found — skip")
            zone_results.append((zone_name, 0, 0))
        except Exception as e:
            print(f"  ❌ {e}")
            zone_results.append((zone_name, 0, 0))

    elapsed = time.time() - t0

    print()
    print("╔" + "═" * 60 + "╗")
    print("║  🏆  FINAL SCOREBOARD" + " " * 38 + "║")
    print("╠" + "═" * 60 + "╣")

    for zone_name, ok, fail in zone_results:
        total = ok + fail
        bar = "█" * ok + "░" * fail
        status = "✅" if fail == 0 and ok > 0 else "⚠️" if ok > 0 else "⏸️"
        print(f"║  {status} {zone_name:25s} {ok:2d}/{total:2d} {bar}")

    print("╠" + "═" * 60 + "╣")
    pct = total_ok / max(total_ok + total_fail, 1) * 100
    print(f"║  TOTAL: {total_ok}/{total_ok + total_fail} bosses ({pct:.0f}%) in {elapsed:.1f}s")
    print("╚" + "═" * 60 + "╝")

    if pct == 100:
        print("\n🎮 GAME COMPLETE — BridNet 1.0 READY FOR RELEASE! 🚀")
    elif pct >= 80:
        print("\n⚔️  Almost there! Fix remaining bosses and try again.")
    else:
        print("\n🗡️  Keep fighting, warrior!")


if __name__ == "__main__":
    main()
