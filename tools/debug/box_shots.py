"""Photograph every text box of docs/boxes.tsv on the marker build: work/qa/shots/box_<name>.png.

    python -X utf8 tools/build.py --marker && python -X utf8 tools/debug/box_shots.py [name ...]

Each shot starts from a cold warp (tools/debug/warp.lua) and passes only if the text log shows the wanted string id at
the wanted place. Eight emulators at a time, about 100 s for all.
"""
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

SHOTS = ROOT / "work/qa/shots"
PDA = "circle/50 down/50 circle/120 circle/220 "
JOB = "circle/60 " * 16
NIGHT = JOB + "down/30 circle/150 circle/200 "
# name: (scene and warp variables, route "key/wait ...", pattern the text log must have)
BOXES = {
    "dialogue": ("event_shuko HEROINE=3", "circle/70 " * 5, r"x=32 y=176 .*\[S20:"),
    "exe_talk": ("bedroom", "-/60", r"x=32 y=176 .*\[X:1CB8"),
    "phone_call": ("part_time_job", NIGHT + "circle/250 right/30 circle/100 circle/300 circle/220", r"x=32 y=176 .*\[F18:"),
    "janitor": ("bedroom", PDA + "right/20 right/20 circle/200 circle/120 circle/200 circle/160", r"x=32 y=176 .*\[F12:"),
    "choice": ("event_shuko HEROINE=3", "circle/70 circle/66", r"x=48 y=176 .*\[S20:"),
    "yes_no": ("part_time_job", NIGHT + "circle/250 right/30 circle/100", r"x=48 y=192 .*\[X:19D0"),
    "title_menu": ("title", "-/300 start/200 start/200", r"x=144 y=144 .*\[X:1904"),
    "pause_menu": ("omake_menu", "circle/100", r"x=144 y=116 .*\[X:2110"),
    "room_menu": ("bedroom", "circle/50", r"x=104 y=72 .*\[X:1D24"),
    "map_area": ("school_map SUB=2", "@1100", r"x=112 y=64 .*\[X:1980"),
    "map_spot": ("school_map SUB=2", "-/20", r"x=104 y=104 .*\[F40:"),
    "date_location": ("event_shuko HEROINE=1 RECORD='18=30' ENTRY=0x98", "circle/80", r"x=\d+ y=96 .*\[F23:"),
    "save_slot": ("bedroom", PDA + "down/20 right/20 circle/200 circle/120 circle/200", r"x=84 y=108 .*\[X:1DF4"),
    "save_title": ("bedroom", PDA + "down/20 circle/200 circle/120 circle/200 circle/200 circle/200", r"x=48 y=112 .*\[F41:"),
    "memcard": ("clear_save", "-/100", r"x=24 y=216 .*\[F41:"),
    "profile": ("bedroom", PDA + "right/20 circle/200", r"x=196 y=78 .*\[F17:"),
    "name_wide": ("omake_menu", "-/20", r"x=120 y=56 .*\[X:2070"),
    "calendar_plan": ("bedroom BOOK=2", PDA + "circle/200 circle/120", r"x=56 y=72 .*\[X:201C"),
    "name_prompt": ("name_entry", "right/40 circle/60", r"x=48 y=80 .*\[X:2038"),
    "omake_label": ("omake_menu", "circle/100 circle/160", r"y=208 .*\[F26:"),
    "credits": ("credits_shuko", "-/200 -/400", r"y=176 .*\[F37:"),
}


def shoot(name: str) -> tuple[str, bool, str]:
    where, route, want = BOXES[name]
    scene, *extra = where.split()
    at = int(route[1:]) if route[0] == "@" else None
    steps = [f"{at + 20 if at else 1500} -"]
    for t in [] if at else route.split():
        key, wait = t.split("/")
        steps += ([] if key == "-" else [f"4 {key}"]) + [f"{wait} -"]
    end = at or sum(int(s.split()[0]) for s in steps) - 2
    out = ROOT / "work/qa/box_runs" / name
    cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", "build/efficus_marker.cue", "--debugger", "--out", str(out),
           "--script", "tools/debug/textlog.lua", "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
           "--route-str", ";".join(steps), "--shots", str(end), "--timeout", "90"]
    for v in extra:
        cmd += ["--var", v]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = out / "log.txt"
    shot = out / f"f{end:06d}.png"
    if r.returncode or not shot.is_file():
        return name, False, f"emulator exit {r.returncode}: {r.stderr[-200:]}"
    if not re.search(want, log.read_text(encoding="utf-8", errors="replace")):
        return name, False, f"text log lacks {want}"
    SHOTS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(shot, SHOTS / f"box_{name}.png")
    return name, True, ""


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        bad = [x for x in ex.map(shoot, sys.argv[1:] or BOXES) if not x[1]]
    for name, _, why in bad:
        print(f"FAIL {name}: {why}")
    print(f"{len(sys.argv[1:] or BOXES) - len(bad)} boxes photographed, {len(bad)} failed")
    sys.exit(bool(bad))
