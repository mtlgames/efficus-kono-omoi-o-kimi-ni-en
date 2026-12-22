"""Japanese text left in a built disc: every script record, FILES record and the EXE through the skill's jp_left.py.

    python -X utf8 tools/left.py [CUE] [jp_left options]      default: build/efficus_en.cue; exit 1 when a run is not in docs/jp_kept.txt

The parts are written to work/qa/left/disc.bin, each at its own multiple of STEP, so an offset names the same place in every
build; work/qa/left/parts.tsv says which part an offset is in.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import fad
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/left"
STEP = 0x100000
KNOWN = "docs/jp_kept.txt"


def main(cue: Path, extra: list[str]) -> int:
    with tempfile.TemporaryDirectory(prefix="efficus_left_") as tmp:
        build.unpack_disc(cue, Path(tmp))
        disc = Path(tmp) / "disc"
        exe = (disc / "SLPS_015.49").read_bytes()
        parts = [("SLPS_015.49", exe)]
        for name in ("SCENA.FAD", "FILES.FAD"):
            records = fad.unpack_archive((disc / name).read_bytes(), fad.read_table(exe, name), allow_raw=name == "FILES.FAD")
            for i, rec in enumerate(records):
                for j, data in enumerate([rec.raw] if rec.is_raw else [e.data for e in rec.entries]):
                    parts.append((f"{name}[{i}] e{j}", data))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "disc.bin", "wb") as f, open(OUT / "parts.tsv", "w", encoding="utf-8", newline="\n") as names:
        for i, (name, data) in enumerate(parts):
            if len(data) > STEP:
                sys.exit(f"{name} is longer than STEP")
            f.write(data.ljust(STEP, b"\0"))
            names.write(f"{i * STEP:08X}\t{len(data):X}\t{name}\n")
    spans = [f"{i * STEP:X}-{i * STEP + len(data) - 1:X}" for i, (_, data) in enumerate(parts) if data]  # not the padding
    (OUT / "ranges.txt").write_text("\n".join(spans), encoding="utf-8")
    known = ["--known", KNOWN] if (ROOT / KNOWN).exists() else []
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/jp_left.py", str(OUT / "disc.bin"), "--sjis",
                           "--ranges", str(OUT / "ranges.txt"), *known, *extra], cwd=ROOT).returncode


if __name__ == "__main__":
    args = sys.argv[1:]
    cue = args.pop(0) if args and args[0].endswith(".cue") else "build/efficus_en.cue"
    sys.exit(main(ROOT / cue, args))
