"""Show every line of text in the game and read each one back from the screen.

    python -X utf8 tools/tour.py [--jp] [--read] [--jobs N] [--only ID ...] [stem ...]     e.g. scena_18; default: all

tools/debug/textstep.lua steps the game's own interpreter through the boxes of script/box/ (19,746 boxes and choice lines) and
then through the fixed fields (phone calls, credits, menus ...: shown in the dialogue box; their own screens are in
tools/screens.py). Each finished box is photographed and every letter compared with the English of script/ drawn with the
build's own font, so a clipped, overrun, missing or wrong line fails.
Work goes to work/qa/text/<block>/: run/ (the shots), log.txt with one "TEXT <address>" line per string read back correctly
(for textcover.py with work/qa/text/strings.tsv), bad.txt. A block whose script record, engine and driver are unchanged
(build/efficus_en.parts.json, written by the build) is not run again; --read only reads the shots there are. --jp runs the same boxes on the original disc into work/qa/text_jp (shots only).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from itertools import permutations
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import dialogue
import fad
import font
import insert
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool

CUE = ROOT / "build/efficus_en.cue"
OUT = ROOT / "work/qa/text"
SIZE = 150  # screens per emulator run
SCENE = {"files_20": "prologue", "files_21": "part_time_job", "files_22": "end_of_term"}
DRIVERS = ("tools/debug/textstep.lua", "tools/debug/warp.lua")
# Drawn only by their own screens (tools/screens.py): console memory-card titles, the letter grid.
NOT_HERE = ("save_title", "name_grid", "exe_name_grid", "exe_default_name")
WHITE = 236  # the letters' fill is (248,248,248); the box dims whatever is behind it
ARROW = {(x, y) for x in range(151, 170) for y in range(207, 218)}  # the "next" arrow bobs over the third line
NAMES = {0x0C: b"Genki", 0x0D: b"Dota", 0x0E: b"Genki-kun"}


def scripts() -> dict[str, tuple[dict, bytes]]:
    src = ROOT / "work/disc"
    if not src.is_dir():
        build.unpack_disc(build.load_rom_spec()[2], ROOT / "work")
    exe = (src / "SLPS_015.49").read_bytes()
    recs = {a: fad.unpack_archive((src / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
            for a in ("SCENA.FAD", "FILES.FAD")}
    return {m["file"][:-5]: (m, recs[m["archive"]][m["record"]].entries[m["entry"]].data) for m in dialogue.scripts()}


def pages(blob: bytes, code_end: int, strings: list[dict], boxes: list[dict]) -> list[dict]:
    """The screens of one script: {shot, ids, tag, parts, lines, speaker, x}; the lines of a choice share one."""
    by_at = {at: b for b in boxes for at in b["at"]}
    tag_en = {r: e["en"] or e["jp"] for e in strings for r in e["refs"]}
    tag_of = {e["jp"]: e["en"] or e["jp"] for e in strings if any(blob[r + 3] == 0x42 for r in e["refs"])}
    tag_id = {r: e["id"] for e in strings if e["group"] == "speaker" and e["en"] for r in e["refs"]}
    out, tag, menu, at = [], None, None, 0
    seen = set()
    while at < code_end:
        op = blob[at + 3]
        if op in (0x30, 0x41):
            tag = None
        elif op == 0x42:
            tag = at
        if op in (0x45, 0x46):
            menu = None
        b = by_at.get(at)
        if b is None:
            at += 4
            continue
        n = b["n"]
        if b["box"] == "choice":
            if menu is None or len(menu["ids"]) == 3:
                menu = {"shot": b["id"], "tag": None, "parts": [], "ids": [], "lines": [], "speaker": "", "x": 40}
                out.append(menu)
            menu["parts"].append(f"{at:x}:{n}")
            menu["ids"].append(b["id"])
            menu["lines"].append(font.encode(b["en"]))
        elif b["id"] not in seen:
            who = dialogue.SPEAKERS.get(b["id"])
            out.append({"shot": b["id"], "tag": tag, "tag_id": None if who else tag_id.get(tag), "parts": [f"{at:x}:{n}"], "ids": [b["id"]], "x": 24,
                        "lines": [encode(ln) for ln in dialogue.wrap(b["en"], dialogue.BOX_PX["dialogue"])],
                        "speaker": tag_of[who] if who else tag_en.get(tag, "")})
        seen.add(b["id"])
        at += 4 * n
    shown, keep = set(), []
    for p in out:
        if not shown.issuperset(p["ids"]):
            keep.append(p)
            shown.update(p["ids"])
    return keep


def fields() -> list[dict]:
    """Every translated fixed field as a screen of its own; a repeated text is shown once."""
    out = {}
    for es in insert.load_script().values():
        for e in es:
            if e["en"] and "slot_len" in e and e["group"] not in NOT_HERE:
                s = font.encode(e["en"].removesuffix("{nl}"), e["slot_len"])
                p = out.setdefault(s, {"shot": e["id"].replace(":", "_"), "tag": None, "parts": ["=" + s.hex()], "ids": [],
                                       "lines": s.split(b"\n"), "speaker": "", "x": 24})
                p["ids"].append(e["id"])
    return list(out.values())


def encode(line: str) -> list | bytes:
    """A line's bytes; with a <name> call, a list of pieces with None for the call."""
    if dialogue.NAME not in line:
        return font.encode(line)
    return [None if p == dialogue.NAME else font.encode(p) for p in re.split(f"({dialogue.NAME})", line)]


@cache
def glyph(code: int) -> tuple[list[tuple[int, int]], set[tuple[int, int]], int]:
    """(solid pixels, all pixels, width) of one character code."""
    cells, widths = font.glyphs()
    cell = cells.get(code)
    px = {(x, y): cell[y * 8 + x // 2] >> 4 * (x % 2) & 15 for y in range(16) for x in range(16)} if cell else {}
    return [p for p, v in px.items() if v == 1], {p for p, v in px.items() if v}, widths[code]


def compare(white: set[tuple[int, int]], x: int, y: int, text: bytes) -> tuple[int, set[tuple[int, int]], int]:
    """(solid pixels of `text` at x, y that aren't white on screen, every pixel it may touch, end x)."""
    lost, area = 0, set()
    for code, name in NAMES.items():
        text = text.replace(bytes([code]), name)
    for code in text.replace(b"\x81\x40", b"\0"):
        if not code:  # a wide space: nothing may be drawn there
            x += 16
            continue
        if code < 0x0A:  # icons: the original's cells, not drawn from our font
            area |= {(x + i, y + j) for i in range(16) for j in range(16)}
            x += 16
            continue
        solid, every, w = glyph(code)
        lost += sum((x + i, y + j) not in white and (x + i, y + j) not in ARROW for i, j in solid)
        area |= {(x + i, y + j) for i, j in every}
        x += w
    return lost, area, x


def read_back(shot: Path, page: dict, calls: list[bytes]) -> str:
    """'' when the screen shows exactly the page's text, else what is wrong."""
    if not shot.is_file():
        return "no shot"
    px = Image.open(shot).convert("RGB").load()
    white = {(x, y) for y in range(136, 218) for x in range(page["x"] - 8, 308)
             if min(px[x, y]) >= (WHITE if page["x"] == 24 else 150)}  # choice lines are grey, past the cursor
    allowed, errors = set(), []
    lines = page["lines"][-3:]
    ys = [168, 184, 200]
    if page["x"] == 40:  # the game shuffles the lines of a choice, the one under the cursor sits 2 px lower
        def at(y: int, text: bytes) -> int:  # the others are still sliding by 1 px
            return min((y, y + 1, y + 2), key=lambda k: compare(white, 40, k, text)[0])
        lines = min(permutations(lines), key=lambda o: sum(compare(white, 40, at(y, t), t)[0] for y, t in zip(ys, o)))
        ys = [at(y, t) for y, t in zip(ys, lines)]
    rows = [(page["x"], y, t) for y, t in zip(ys, lines)]
    if page["tag"] is not None:
        rows.append((28, 136, font.encode(page["speaker"])))
    for x, y, text in rows:
        for part in text if isinstance(text, list) else [text]:
            if part is None:  # any of the names this script's 0x52 calls can draw
                good = [h for c in calls if (h := compare(white, x, y, c))[0] == 0]
                if not good:
                    errors.append(f"no known name at x={x} y={y}")
                    break
                _, area, x = max(good, key=lambda h: h[2])
            else:
                lost, area, x = compare(white, x, y, part)
                if lost > 1:  # 1: a letter's shadow on the letter before it ("TT")
                    errors.append(f"{lost} px missing in {part!r}")
            allowed |= area
        if x > 296:
            errors.append(f"line ends at x={x}: {text!r}")
    other = {p for p in white if p[1] >= 164} - allowed - ARROW  # above that: the plate's border
    if len(other) > 6 and not errors:
        xs, ys = zip(*other)
        errors.append(f"{len(other)} px of other ink, x {min(xs)}..{max(xs)} y {min(ys)}..{max(ys)}")
    return "; ".join(errors)


def read_block(folder: Path, ps: list[dict], calls: list[bytes], number: dict[str, int]) -> list[str]:
    good, bad = [], []
    for p in ps:
        why = read_back(folder / "run" / f"{p['shot']}.png", p, calls)
        if why:
            bad.append(f"{p['shot']}\t{why}\t{p['speaker']}: {p['lines']}")
        else:
            good += [f"TEXT {number[i]:X}\n" for i in p["ids"] + ([p["tag_id"]] if p["tag"] is not None and p.get("tag_id") else [])]
    (folder / "log.txt").write_text("".join(good), encoding="utf-8", newline="\n")
    (folder / "bad.txt").write_text("".join(b + "\n" for b in bad), encoding="utf-8", newline="\n")
    return bad


def samples(blocks: dict, folder: Path) -> None:
    """For the reviewers' eyes, text_<stem>.png: the 12 fullest boxes of each script, enlarged."""
    by_stem = {}
    for name, (stem, ps) in blocks.items():
        by_stem.setdefault(stem, []).extend((sum(len(ln) for ln in p["lines"]), OUT / name / "run" / f"{p['shot']}.png") for p in ps)
    folder.mkdir(parents=True, exist_ok=True)
    for stem, shots in by_stem.items():
        best = [f for _, f in sorted(shots, reverse=True) if f.is_file()][:12]
        sheet = Image.new("RGB", (2 * 648, (len(best) + 1) // 2 * 216), (64, 0, 64))
        for i, f in enumerate(best):
            sheet.paste(Image.open(f).convert("RGB").crop((0, 130, 320, 234)).resize((640, 208)), (i % 2 * 648, i // 2 * 216))
        sheet.save(folder / f"text_{stem}.png")


def start_state(cue: Path) -> Path:
    """A savestate of this very build just before the frame warp.lua warps from; made again when the disc changes."""
    st = cue.with_suffix(".bin").stat()
    out = ROOT / f"work/qa/start/{cue.stem.split(' ')[0]}_{st.st_size:x}_{st.st_mtime_ns:x}.sstate"
    if not out.is_file():
        out.parent.mkdir(parents=True, exist_ok=True)
        for old in out.parent.glob(cue.stem.split(" ")[0] + "_*.sstate"):
            old.unlink()
        code = run_cmd([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(cue), "--debugger", "--frames", "940", "--out",
                        str(out.parent / "run"), "--state-out", str(out)], out.with_suffix(".log"), 120)
        if code or not out.is_file():
            sys.exit(f"no start state: {out.with_suffix('.log')}")
    return out


def blocks_of(stems: list[str], only: list[str]) -> tuple[dict, dict]:
    """{block name: (stem, screens)} and {stem: the names its 0x52 calls can draw}."""
    text, boxes = insert.load_script(), dialogue.load()
    todo = {s: pages(blob, meta["code_end"], text[s], boxes[s]) for s, (meta, blob) in scripts().items()} | {"fields": fields()}
    blocks, calls = {}, {"fields": []}
    for stem, ps in todo.items():
        if stems and stem not in stems:
            continue
        if stem != "fields":
            calls[stem] = sorted({font.encode(e["en"] or e["jp"]) for e in (*boxes[stem], *text[stem])
                                  if e["en"] and insert.CALL_NAME.fullmatch(e["jp"]) or e["jp"] in font.NAME_MAX
                                  or e["id"] in dialogue.MID_LINE})
        if only:
            ps = [p for p in ps if set(p["ids"]) & set(only)]
        for i in range(0, len(ps), SIZE):
            k = next((k for k, p in enumerate(ps[i:i + SIZE]) if p["x"] == 24), 0)
            ps.insert(i, ps.pop(i + k))  # a choice as a run's first screen never opens: there is no box yet
            seen = set()
            for p in ps[i:i + SIZE]:  # a plate takes 30 frames to open: show each name once per run
                plate = p["speaker"], p.get("tag_id")
                if plate in seen and not only:
                    p["tag"] = None
                seen.add(plate)
            blocks[f"{stem}_{i // SIZE:02d}" + ("_only" if only else "")] = (stem, ps[i:i + SIZE])
    return blocks, calls


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stems", nargs="*")
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--read", action="store_true", help="read the shots again, run nothing")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--only", nargs="*", default=[], help="string or box ids: show just these")
    a = ap.parse_args()
    cue = build.load_rom_spec()[2] if a.jp else CUE
    root = ROOT / "work/qa/text_jp" if a.jp else OUT
    driver = hashlib.sha1(b"".join((ROOT / f).read_bytes() for f in DRIVERS)).hexdigest()
    parts = {} if a.jp else json.loads(cue.with_suffix(".parts.json").read_text(encoding="utf-8"))
    blocks, calls = blocks_of(a.stems, a.only)
    print(f"{cue.name}: {sum(len(b[1]) for b in blocks.values())} screens in {len(blocks)} runs", flush=True)
    start = None if a.read else start_state(cue)

    def run(name: str) -> int:
        stem, ps = blocks[name]
        out = root / name
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        (out / "steps.txt").write_text("".join(
            f"{p['shot']} {'-' if p['tag'] is None else format(p['tag'], 'x')} {' '.join(p['parts'])}\n" for p in ps),
            encoding="utf-8", newline="\n")
        cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(cue), "--debugger", "--out", str(out / "run"),
               "--state-in", str(start), "--script", "tools/debug/warp.lua", "--script", "tools/debug/textstep.lua",
               "--var", f"STEP_LIST='{(out / 'steps.txt').as_posix()}'", "--frames", str(3000 + 60 * len(ps)), "--timeout", "900"]
        if stem in SCENE:
            cmd += ["--var", f"SCENE='{SCENE[stem]}'"]
        else:
            cmd += ["--var", "SCENE='event_shuko'", "--var", f"RECORD='18={0 if stem == 'fields' else int(stem[-2:])}'"]
        return run_cmd(cmd, out / "emu.log", 960)

    def key(name: str) -> str:
        stem, ps = blocks[name]
        return hashlib.sha1((driver + parts.get("engine", "") + parts.get(stem, "") + repr(ps)).encode()).hexdigest()

    results = {} if a.read else run_pool(list(blocks), run, key=key, marker=lambda n: root / n / "done", workers=a.jobs)
    failed = [n for n, r in results.items() if r.startswith("FAIL")]
    if a.jp:
        sys.exit(bool(failed) and f"runs failed: {failed}")
    number = {i: k for k, i in enumerate(  # everything translated, on this tour or not
        [b["id"] for bs in dialogue.load().values() for b in bs] + [e["id"] for es in insert.load_script().values() for e in es if e["en"]])}
    (root / "strings.tsv").write_text("".join(f"{i}\t{k:X}\n" for i, k in number.items()), encoding="utf-8", newline="\n")
    with ProcessPoolExecutor(8) as ex:
        jobs = [ex.submit(read_block, root / n, ps, calls[stem], number) for n, (stem, ps) in blocks.items() if n not in failed]
        bad = [ln for j in jobs for ln in j.result()]
    if not a.only:
        samples(blocks, ROOT / "work/qa/sheets")
    print(f"{len(bad)} screens not read back,{len(failed)} runs failed {failed[:9]}")
    print("\n".join(bad[:40]))
    sys.exit(bool(bad or failed))


if __name__ == "__main__":
    main()
