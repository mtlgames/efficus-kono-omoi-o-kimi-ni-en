"""Tour of the game's own screens (menus, PDA, phone, maps, name entry, credits, extras, scene openings) for visual QA.

    python -X utf8 tools/screens.py [--jp] [--jobs N] [name ...]        default: every row of tools/debug/screens.tsv

Each row is played from a cold warp (tools/debug/warp.lua) and photographed after every key press; the shots become one or
more sheets work/qa/sheets/<name>[_2 ..].png (--jp: the original disc, same keys, work/qa/sheets_jp/). Frames stay in
work/qa/screens[_jp]/<name>/. The text of the scripts is read back by tools/tour.py; this tour is for what a reader has to see.

screens.tsv: name, scene and warp variables (SAV=file for a memory card), keys "key/frames to wait ..": a press of 5 frames,
or longer with "right:200/30". "-/60" only waits,
"(circle/60 right/20)*3" repeats, "!" before a key keeps its shot off the sheet.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import tour
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
from PIL import Image
from pool import run_cmd, run_pool

LIST = ROOT / "tools/debug/screens.tsv"
FIRST = 560  # frames from the warp to the first key: every scene has faded in by then
COLS, ROWS = 3, 4


def rows() -> dict[str, tuple[str, str]]:
    out = {}
    for ln in LIST.read_text(encoding="utf-8").splitlines():
        if ln and ln[0] != "#":
            name, scene, keys = ln.split("\t")
            out[name] = (scene, keys)
    return out


def keys(route: str) -> list[tuple[str, int, bool]]:
    """[(frames and key, frames to wait, on the sheet?)]"""
    while m := re.search(r"\(([^()]*)\)\*(\d+)", route):
        route = route[:m.start()] + " ".join([m[1]] * int(m[2])) + route[m.end():]
    out = []
    for k, n in (t.split("/") for t in route.split()):
        key, _, hold = k.lstrip("!").partition(":")
        out.append((f"{0 if key == '-' else hold or 5} {key}", int(n), k[0] != "!"))
    return out


def shoot(cue: Path, start: Path, name: str, out: Path) -> int:
    scene, route = rows()[name]
    at = FIRST + 940 * ("SAV=" in scene)  # with a memory card there is no start state: the boot comes first
    steps, shots = [f"{at} -"], [at - 2]
    for key, wait, keep in keys(route):
        hold = int(key.split()[0])
        steps += [key] * bool(hold) + [f"{wait} -"]
        at += hold + wait
        if keep:
            shots.append(at - 2)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(cue), "--out", str(out / "run"), "--script", "tools/debug/warp.lua",
           "--route-str", ";".join(steps), "--shots", ",".join(map(str, shots)), "--timeout", "600"]
    scene, *extra = re.findall(r"[^\s']+(?:'[^']*')?", scene)
    if scene != "-":
        cmd += ["--var", f"SCENE='{scene}'"]
    sav = [v[4:] for v in extra if v.startswith("SAV=")]
    if sav:
        cmd += ["--sav", sav[0]]
    else:
        cmd += ["--state-in", str(start)]
    for v in extra:
        if not v.startswith("SAV="):
            cmd += ["--var", v]
    return run_cmd(cmd, out / "emu.log", 660)


def sheets(name: str, frames: Path, folder: Path) -> list[Path]:
    """Full-size frames, 12 to a sheet, a frame that repeats the one before left out."""
    tiles = []
    for f in sorted(frames.glob("f*.png")):
        im = Image.open(f).convert("RGB")
        im = im if im.size == (320, 240) else im.resize((320, 240))
        if not tiles or im.tobytes() != tiles[-1].tobytes():
            tiles.append(im)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{name}*.png"):
        if re.fullmatch(re.escape(name) + r"(_\d+)?", old.stem):
            old.unlink()
    made = []
    for i in range(0, len(tiles), COLS * ROWS):
        part = tiles[i:i + COLS * ROWS]
        sheet = Image.new("RGB", (COLS * 324, (len(part) + COLS - 1) // COLS * 244), (64, 0, 64))
        for k, im in enumerate(part):
            sheet.paste(im, (k % COLS * 324, k // COLS * 244))
        made.append(folder / f"{name}{f'_{i // (COLS * ROWS) + 1}' if i else ''}.png")
        sheet.save(made[-1])
    return made


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    names = a.names or list(rows())
    cue = build.load_rom_spec()[2] if a.jp else tour.CUE
    frames, folder = (ROOT / f"work/qa/{d}{'_jp' * a.jp}" for d in ("screens", "sheets"))
    start = tour.start_state(cue)
    st = cue.with_suffix(".bin").stat()
    code = (ROOT / "tools/debug/warp.lua").read_bytes()
    results = run_pool(names, lambda n: shoot(cue, start, n, frames / n), workers=a.jobs,
                       key=lambda n: tour.hashlib.sha1(repr((rows()[n], st.st_size, st.st_mtime_ns, code)).encode()).hexdigest(),
                       marker=lambda n: frames / n / "done")
    failed = [n for n, r in results.items() if r.startswith("FAIL")]
    made = [p for n in names if n not in failed for p in sheets(n, frames / n / "run", folder)]
    print(f"{cue.name}: {len(names) - len(failed)} of {len(names)} played, {len(made)} sheets in {folder}")
    sys.exit(f"failed: {failed}" if failed else 0)


if __name__ == "__main__":
    main()
