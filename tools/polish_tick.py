"""Close open lines of docs/polish.md: "fixed" only when script/ really holds the fix, else "waived: <reason>".

    python -X utf8 tools/polish_tick.py FIX.tsv [WAIVE.tsv]     id<TAB>English as given to `batches.py fix`; id<TAB>reason

Exit 1 while a fix is missing from script/ or a line stays open; both are printed.
"""
import re
import sys
from pathlib import Path

import batches

POLISH = Path(__file__).resolve().parents[1] / "docs/polish.md"


def main(fix: str, waive: str | None = None) -> int:
    rows = [dict(batches.read_tsv(Path(p))) if p else {} for p in (fix, waive)]
    now = {k: e.get("en") for k, e in batches.index().items()}
    missing = [k for k, en in rows[0].items() if now.get(k) != en]
    print(*(f"not in script/: {k}" for k in missing), sep="\n", end="\n" * bool(missing))
    lines, still_open = POLISH.read_text(encoding="utf-8").split("\n"), 0
    for i, line in enumerate(lines):
        if not line.startswith("- [ ]"):
            continue
        m = re.match(r"- \[ \] `?(\w+[.:][0-9A-F]+)", line)
        key = m[1] if m else ""
        if key in rows[0] and key not in missing:
            lines[i] = f"- [x]{line[5:]} - fixed"
        elif key in rows[1]:
            lines[i] = f"- [x]{line[5:]} - waived: {rows[1][key]}"
        else:
            still_open += 1
            print("open:", line[:200])
    POLISH.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return bool(missing or still_open)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
