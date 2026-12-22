"""Width gate: every text group has a measured box with a shot, and every English line fits its box in pixels.

    python -X utf8 tools/width.py

Writes work/text.tsv for the skill's boxes.py (rows + shots), then measures the English itself (tools/font.py).
"""
from __future__ import annotations

import subprocess
import sys

import dialogue
import font
import insert
from skill import SCRIPTS

TEXT = insert.ROOT / "work/text.tsv"


def too_wide(text: dict[str, str]) -> list[str]:
    """Lines of `text` ({id: English}) wider than their box, joined lines included."""
    limit = insert.box_limits()
    entries = {e["id"]: e for es in insert.load_script().values() for e in es}
    boxes = {e["id"]: e for es in dialogue.load().values() for e in es}
    out = [f"{i}: {p}" for i in text.keys() & boxes.keys() for p in dialogue.problems(boxes[i], text[i])]
    for i, s in text.items():
        if i in boxes:
            continue
        e = entries[i]
        px = insert.NAME_PX if insert.CALL_NAME.fullmatch(e["jp"]) else limit[e["group"]]
        for line in s.split("{nl}"):
            if font.width(line) > px:
                out.append(f"{i}: {font.width(line)} px, the {e['group']} box holds {px}: {line}")
    for ids in insert.joined_lines():
        parts = [text.get(i, "") for i in ids if i != "<name>"]
        px = font.width("".join(parts)) + insert.NAME_PX * ids.count("<name>")
        if all(parts) and px > limit["dialogue"]:
            out.append(f"{'+'.join(ids)}: {px} px joined, the box holds {limit['dialogue']}: {' + '.join(parts)}")
    return out


def main() -> int:
    rows = [f"{e['id']}\t{e['group']}\t{e['jp']}\t{e['en']}".replace("{nl}", r"\n")
            for es in insert.load_script().values() for e in es if e["status"] != "data"]
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    rc = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/boxes.py", str(TEXT), "docs/boxes.tsv"],
                        cwd=insert.ROOT).returncode
    wide = too_wide(insert.translated())
    print("\n".join(wide[:40]) or "width: every English line fits")
    return 1 if rc or wide else 0


if __name__ == "__main__":
    sys.exit(main())
