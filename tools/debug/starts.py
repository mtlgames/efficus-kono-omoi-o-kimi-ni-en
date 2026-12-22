"""Savestates at the start of every chapter's biggest scenes, for agent playtesters.

    python -X utf8 tools/debug/starts.py CUE OUT [--per 3] [scena_18 ...]

Events start where the script's own jump table sends the game (--per: how many, the longest ones), dates in the
evening bedroom (phone her, meet her on the day), daily talks on the first morning, both with that girl's affection high. When a scene ends the game goes on by itself on the town map.
Writes OUT/<name>.psx and .png, and OUT/starts.tsv (state, text boxes in the scene, first English line). A state only works
with the CUE it was made on.
"""
import argparse
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import dialogue
import tour
from skill import SCRIPTS

FRAMES = 1560  # warp at ~960, scene faded in and its first box up
JUMP = 0x3C
EVENING = "'800ABC16=15 800ABC4C=9F 800ABC4D=86 800ABC4E=01'"  # 21:00, 99,999 yen


def starts(record: int, blob: bytes, code_end: int, boxes: list[dict], per: int) -> list[tuple[str, dict, int, str]]:
    """(name suffix, warp variables, boxes, first line) of each start in one script."""
    lines = sorted((at, e["en"]) for e in boxes for at in e["at"])
    if 3 <= record <= 12:  # daily talks, girls 0-9
        return [("_day", {"SCENE": "'morning_wakeup'", "LOVE": 200, "ONLY": record - 3}, len(lines), "(2 October, morning)")]
    if 30 <= record <= 37:  # a date needs the appointment the phone makes
        return [("_phone", {"SCENE": "'bedroom'", "LOVE": 200, "ONLY": record - 30, "POKE": EVENING}, len(lines), "(1 October, 9 PM)")]
    girl = record - 17 if 18 <= record <= 27 else 1
    warp = {"SCENE": "'event_shuko'", "HEROINE": girl, "RECORD": f"'{17 + girl}={record}'"}
    table, run = [], []  # the longest run of jumps; a script without one starts at 0
    for word in struct.unpack_from(f"<{code_end // 4}I", blob):
        run = run + [word & 0xFFFFFF] if word >> 24 == JUMP else []
        table = max(table, run, key=len)
    head = struct.unpack_from("<I", blob)[0] & 0xFFFFFF
    begin = sorted(set(table)) if len(table) > 2 or len(table) == 2 and table[0] == head else [0]
    parts = [[ln for ln in lines if lo <= ln[0] < hi] for lo, hi in zip(begin, begin[1:] + [code_end])]
    best = sorted(zip(begin, parts), key=lambda p: -len(p[1]))[:per]
    # warp.lua puts its jump in the first two words: an entry there would jump to itself, and is where the game starts anyway
    return [(f"_{lo:04X}", {**warp, **({"ENTRY": lo} if lo >= 8 else {})}, len(p), p[0][1]) for lo, p in best if p]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cue")
    ap.add_argument("out", type=Path)
    ap.add_argument("--per", type=int, default=3)
    ap.add_argument("scripts", nargs="*")
    a = ap.parse_intermixed_args()
    a.out.mkdir(parents=True, exist_ok=True)
    boxes = dialogue.load()
    jobs = [(stem + suffix, warp, count, first) for stem, (meta, blob) in tour.scripts().items()
            if stem.startswith("scena_") and boxes.get(stem) and (not a.scripts or stem in a.scripts)
            for suffix, warp, count, first in starts(meta["record"], blob, meta["code_end"], boxes[stem], a.per)]

    def shoot(job) -> bool:
        name, warp, *_ = job
        run = a.out / "run" / name
        cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", a.cue, "--out", str(run), "--script", "tools/debug/warp.lua",
               "--frames", str(FRAMES), "--state-out", str(a.out / f"{name}.psx")]
        for k, v in warp.items():
            cmd += ["--var", f"{k}={v}"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        log = run / "log.txt"
        want = "ENTRY frame" if "ENTRY" in warp else "WARP"
        ok = r.returncode == 0 and want in log.read_text(encoding="utf-8", errors="replace")
        if ok:
            shutil.copy(run / "final.png", a.out / f"{name}.png")
        else:
            print(f"{name}: failed, see {run}")
        return ok

    with ThreadPoolExecutor(8) as pool:  # emu.py queues for the machine's emulator slots
        done = list(pool.map(shoot, jobs))
    with open(a.out / "starts.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{name}\t{count}\t{first}\n" for ok, (name, _, count, first) in zip(done, jobs) if ok)
    print(f"{sum(done)}/{len(jobs)} states")
    sys.exit(not all(done))


if __name__ == "__main__":
    main()
