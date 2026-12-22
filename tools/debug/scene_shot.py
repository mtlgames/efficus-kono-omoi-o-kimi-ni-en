"""Warp to a scene, press buttons, keep shots: how the graphics redraws are looked at in the game.

    python -X utf8 tools/debug/scene_shot.py CUE NAME "SCENE [VAR=1 ..]" "key/wait key/wait ..." [--dump LO:HI] [--every]

Shots land in work/qa/scenes/NAME/ (the last frame, or one per key press with --every). --dump also writes RAM LO..HI (hex) to
ram.bin there. Scenes: tools/debug/scenes.tsv; "-/60" only waits.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS


def shoot(cue: str, name: str, where: str, route: str, dump: str | None = None, every: bool = False) -> Path:
    scene, *extra = where.split()
    steps, at, shots = ["1500 -"], 1500, []
    for t in route.split():
        key, wait = t.split("/")
        shots.append(at - 2)
        steps += ([] if key == "-" else [f"4 {key}"]) + [f"{wait} -"]
        at += int(wait) + (0 if key == "-" else 4)
    shots = shots * every + [at - 2]
    out = ROOT / "work/qa/scenes" / name
    cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", cue, "--debugger", "--out", str(out), "--script", "tools/debug/warp.lua",
           "--var", f"SCENE='{scene}'", "--route-str", ";".join(steps), "--shots", ",".join(map(str, shots)), "--timeout", "110"]
    for v in extra:
        cmd += ["--var", v]
    if dump:
        lo, hi = dump.split(":")
        cmd += ["--script", "tools/debug/dump.lua", "--var", f"DLO=0x{lo}", "--var", f"DHI=0x{hi}", "--var", f"DAT={at - 2}",
                "--var", f"DFILE='{(out / 'ram.bin').as_posix()}'"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"{name}: emulator exit {r.returncode}: {r.stderr[-300:]}")
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    every = "--every" in args
    dump = args[args.index("--dump") + 1] if "--dump" in args else None
    print(shoot(*args[:4], dump=dump, every=every))
