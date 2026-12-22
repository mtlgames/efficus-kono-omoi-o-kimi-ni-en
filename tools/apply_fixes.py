"""Apply vetted review drafts: python -X utf8 tools/apply_fixes.py b048 b049 .. [--skip id ..]    (after tools/review_fixes.py)"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
cut = args.index("--skip") if "--skip" in args else len(args)
names, skip = args[:cut], set(args[cut + 1:])
rows = {}
for name in names:
    for line in (ROOT / f"work/tl/fix_{name}.tsv").read_text(encoding="utf-8").splitlines():
        key, _, en = line.partition("\t")
        if key and key not in skip:
            rows[key] = en
path = ROOT / f"work/tl/fixed_{names[0]}_{names[-1]}.tsv"
path.write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8", newline="\n")
sys.exit(subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", str(path), "--since", "none"], cwd=ROOT).returncode)
