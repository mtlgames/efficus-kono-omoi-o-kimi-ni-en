"""Draft a fix file from review reports, to be judged line by line before it is applied.

    python -X utf8 tools/review_fixes.py b048 b049 ..    writes work/tl/fix_<name>.tsv and prints each JP / now / new

A finding is `- [`]id[`] - gist - problem - suggested EN`; the text after the last " - " is the draft. Delete or edit rows in the
file, then `batches.py fix work/tl/fix_<name>.tsv` checks and writes them.
"""
import re
import sys
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
FINDING = re.compile(r"^\s*(?:[-*]\s+)?[`*]*((?:[fs]\d\d|files_\d+|slps_015_49|x)[.:]?[0-9A-Za-z_.:@]*)[`*]*\s+(?:\([^)]*\)\s+)?-\s+(.*)$")


def findings(report: str) -> list[tuple[str, str, str, str]]:
    """(severity, id, problem, suggested English) of every finding line."""
    out, severity = [], "?"
    for line in report.splitlines():
        if m := re.match(r"#+\s*\W*(Critical|Important|Minor|Assessment)", line):
            severity = m[1]
        elif m := FINDING.match(line):
            head, _, new = m[2].rpartition(" - ")
            out.append((severity, m[1], head, new.strip().strip("`").strip()))
    return out


def main(names: list[str]) -> None:
    entries, terms = batches.index(), batches.glossary()
    for name in names:
        rows = []
        for severity, key, problem, new in findings((ROOT / f"work/review/{name}.report.md").read_text(encoding="utf-8")):
            if key not in entries:
                print(f"?? {key}: no such entry | {new}")
                continue
            new = new[1:-1] if new[:1] == new[-1:] == '"' and '"' not in new[1:-1] else new
            if new == entries[key].get("en"):
                continue
            tag = re.search(r"speaker (tag|label|metadata)", problem + new)
            bad = batches.problems(entries[key], new, terms)
            print(f"{severity[:1]} {key} {batches.shown(entries[key]['jp'])}\n  now {entries[key].get('en') or '(not merged)'}\n  new {new}")
            if severity != "Minor" or bad:
                print(f"  why {problem[:260]}")
            if bad:
                print(f"  LEFT OUT{' (speaker tag)' * bool(tag)}: {'; '.join(bad)[:160]}")
            else:
                rows.append(f"{key}\t{new}")
        (ROOT / f"work/tl/fix_{name}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
