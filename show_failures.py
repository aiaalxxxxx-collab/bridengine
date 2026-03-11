"""Show failed test details."""
import subprocess, sys

# 1. Show FAILED test details
result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=long", 
     "-k", "test_import or test_theme or test_dtn or test_failover or test_router or test_full_flow or test_sealed",
     "--no-header"],
    capture_output=True, text=True, cwd="."
)
print(result.stdout[-5000:] if len(result.stdout) > 5000 else result.stdout)
print(result.stderr[-2000:] if len(result.stderr) > 2000 else result.stderr)

# 2. Show broken fixture files (line 13-16)
print("\n" + "="*60)
print("BROKEN FIXTURE FILES:")
print("="*60)
for f in ["test_ble_bridge.py","test_integration.py","test_network_layer.py",
          "test_production_mvp.py","test_wow_features.py"]:
    path = f"tests/{f}"
    try:
        with open(path) as fh:
            lines = fh.readlines()[:20]
        print(f"\n--- {f} (first 20 lines) ---")
        for i,l in enumerate(lines,1):
            print(f"  {i:3d} | {l.rstrip()}")
    except FileNotFoundError:
        print(f"  {path} NOT FOUND")
