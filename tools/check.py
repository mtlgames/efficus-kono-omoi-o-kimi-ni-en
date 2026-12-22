"""One-command check (pre-commit hook): every test file, the text lint and the width gate, side by side. Exit code gates."""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [["-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", str(t)] for t in sorted((ROOT / "tests").glob("test_*.py"))]
STEPS += [["tools/batches.py", "lint"], ["tools/width.py"]]

t0 = time.monotonic()
runs = [(step, subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")) for step in STEPS]
failed = 0
for step, run in runs:
    out = run.communicate()[0].strip()
    name = Path(step[-1]).name
    failed += run.returncode != 0
    print(f"{'FAIL' if run.returncode else 'ok':4} {name}: {out[-3000:] if run.returncode else out.splitlines()[-1] if out else ''}")
print(f"{len(runs) - failed}/{len(runs)} passed in {time.monotonic() - t0:.0f}s")
sys.exit(failed != 0)
