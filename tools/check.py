"""One-command check (pre-commit hook). Exit code gates the commit; stops at the first failing step."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (["-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],)

for step in STEPS:
    r = subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT)
    if r.returncode:
        sys.exit(r.returncode)
