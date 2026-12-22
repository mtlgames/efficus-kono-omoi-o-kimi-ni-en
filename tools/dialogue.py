"""Text boxes of the bytecode scripts as translation units: script/box/<stem>.json, one entry per box or choice line.

    python -X utf8 tools/dialogue.py      write script/box/ from the disc files, keeping the English already there

A box is a run of 0x43 (draw string) and 0x52 (draw what the speaker calls the player, "<name>") words. Nothing jumps into
the middle of one, so its words can be refilled freely: `words` wraps the English to the box and cuts it into as many
pieces as the box has words. One string may run over several lines (asm/engine.asm, op43_string). A box repeated in one
script by the same speaker is one entry with several offsets in `at`.
"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

import fad
import font

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BOXES = SCRIPT / "box"
NAME = "<name>"
NAME_PX = 100  # room for the widest thing a character calls the player: "<first>-kun"
BOX_PX = {"dialogue": 272, "choice": 240}  # as docs/boxes.tsv
SPACE_PX = font.width(" ")
LINES = 3  # a fourth line scrolls the first one away without a key press
SHARE_FROM = 14  # shorter repeated boxes ("ああ、そうだけど。") stay separate: their English depends on the scene
# Names a 0x52 call draws inside s00.048C ("それじゃ、柊子{nl}またね。"): the English goes on behind them, so no line break.
MID_LINE = {f"s00.{o:04X}" for o in range(0x37C, 0x3C4, 8)}
TOKEN = re.compile(r"<name>|\{[a-z]+\}|\s+|[^\s<{]+|.")
# {box id: who really speaks}, where the Japanese game shows the wrong name; insert.py corrects the tag
SPEAKERS = dict(x.split("\t") for x in (SCRIPT / "speakers.tsv").read_text(encoding="utf-8").splitlines() if x[:1] not in ("", "#"))


def scripts() -> list[dict]:
    man = json.loads((SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    return man["scena_scripts"] + man["files_scripts"]


def load() -> dict[str, list[dict]]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(BOXES.glob("*.json"))}


def runs(blob: bytes, code_end: int, jp: dict[int, str]):
    """(kind, offset, word count, speaker, Japanese, scene number) of each box and choice line, in script order."""
    code = struct.unpack_from(f"<{code_end // 4}I", blob)
    ops = [w >> 24 for w in code]

    def text(i: int) -> str | None:
        arg = code[i] & 0xFFFFFF
        if ops[i] == 0x43:
            return jp.get(arg)
        return NAME if ops[i] == 0x52 and arg < code_end else None

    i, speaker, scene = 0, "", 0
    while i < len(code):
        if ops[i] == 0x30:  # end of a scene's code
            speaker, scene = "", scene + 1
        elif ops[i] == 0x41:  # wait for a key, clear the box
            speaker = ""
        elif ops[i] == 0x42:
            speaker = jp.get(code[i] & 0xFFFFFF, "")
        elif ops[i] == 0x47 and (code[i] & 0xFFFFFF) in jp:
            yield "choice", i * 4, 1, "", jp[code[i] & 0xFFFFFF], scene
        elif text(i) is not None:
            start, parts = i, []
            while i < len(code) and (t := text(i)) is not None:
                parts.append(t)
                i += 1
            yield "dialogue", start * 4, i - start, speaker, "".join(parts), scene
            continue
        i += 1


def wrap(en: str, px: int) -> list[str]:
    """Lines of at most px pixels, as few as possible and then as even as possible; {nl} forces a break."""
    lines = []
    for part in en.split("{nl}"):
        words = [(w, width(w)) for w in part.split(" ")]
        count = len(greedy(words, px))
        lo, hi = max(w for _, w in words), px
        while count > 1 and lo < hi:  # the narrowest box that still takes no more lines
            mid = (lo + hi) // 2
            if len(greedy(words, mid)) > count:
                lo = mid + 1
            else:
                hi = mid
        lines += greedy(words, hi)
    return lines


def greedy(words: list[tuple[str, int]], px: int) -> list[str]:
    """Lines filled word by word from (word, its pixels); a line's width is the sum of its words and spaces."""
    lines, used = [[]], 0
    for word, w in words:
        if lines[-1] and used + SPACE_PX + w > px:
            lines.append([])
        used = used + SPACE_PX + w if lines[-1] else w
        lines[-1].append(word)
    return [" ".join(x) for x in lines]


def width(line: str) -> int:
    return font.width(line.replace(NAME, "")) + NAME_PX * line.count(NAME)


def words(en: str, jp: str, count: int, px: int) -> list[str]:
    """The English cut into exactly `count` pieces, each a string or NAME; ValueError when it needs more."""
    text = "{nl}".join(wrap(en, px)) + ("{nl}" if jp.endswith("{nl}") else "")
    pieces = [p for p in re.split(f"({NAME})", text) if p]
    if len(pieces) > count:
        raise ValueError(f"{NAME} splits the box into {len(pieces)} pieces, it holds {count}")
    while len(pieces) < count:
        i, cut = max(((i, c) for i, p in enumerate(pieces) if p != NAME for c in cuts(p)), key=lambda x: x[1][0],
                     default=(None, None))
        if i is None:
            raise ValueError(f"too short: the box needs {count} pieces")
        pieces[i:i + 1] = [pieces[i][:cut[1]], pieces[i][cut[1]:]]
    return pieces


def cuts(piece: str):
    """(rank, position) of the best place to cut a string in two: after a line, after a space, between characters."""
    for rank, pattern in ((3, r"\{nl\}(?=.)"), (2, r" (?=.)"), (1, r"\{[a-z]+\}(?=.)|[^{](?=.)")):
        ends = [m.end() for m in re.finditer(pattern, piece) if not re.search(r"\{[a-z]*$", piece[:m.end()])]
        if ends:
            yield rank, min(ends, key=lambda e: abs(e - len(piece) / 2)) if rank < 3 else ends[0]
            return


def problems(entry: dict, en: str) -> list[str]:
    """Why `en` can't go into this box."""
    px = BOX_PX[entry["box"]]
    try:
        lines = wrap(en, px)
        out = [f"{width(ln)} px, a line holds {px}: {ln}" for ln in lines if width(ln) > px]
        most = max(LINES, entry["jp"].count("{nl}")) if entry["box"] == "dialogue" else 1
        if len(lines) > most:
            out.append(f"{len(lines)} lines, the box holds {most}: " + " / ".join(lines))
        words(en, entry["jp"], entry["n"], px)
    except ValueError as e:
        return [str(e)]
    return out


def shared(jp: str) -> bool:
    return len(jp.replace("{nl}", "")) >= SHARE_FROM


def extract(stem: str, blob: bytes, code_end: int, strings: list[dict], old: dict[str, dict]) -> list[dict]:
    jp = {e["offset"]: e["jp"] for e in strings}
    entries, same = [], {}
    for kind, at, n, speaker, text, scene in runs(blob, code_end, jp):
        if not re.sub(r"<name>|\{nl\}|\s", "", text):
            continue  # script logic, not a text box
        key = (kind, speaker, text, n)
        if shared(text) and key in same:
            same[key]["at"].append(at)
            continue
        eid = f"{stem[0]}{stem[-2:]}.{at:04X}"
        same[key] = {"id": eid, "at": [at], "n": n, "box": kind, "speaker": speaker, "scene": scene, "jp": text,
                     "en": old.get(eid, {}).get("en", "")}
        entries.append(same[key])
    return entries


def main() -> None:
    exe = (ROOT / "work/disc/SLPS_015.49").read_bytes()
    recs = {a: fad.unpack_archive((ROOT / "work/disc" / a).read_bytes(), fad.read_table(exe, a),
                                  allow_raw=a == "FILES.FAD") for a in ("SCENA.FAD", "FILES.FAD")}
    old = {f"{e['id'].split('.')[0]}.{at:04X}": e for es in load().values() for e in es for at in e["at"]}
    BOXES.mkdir(exist_ok=True)
    total = 0
    for meta in scripts():
        stem = meta["file"][:-5]
        blob = recs[meta["archive"]][meta["record"]].entries[meta["entry"]].data
        strings = json.loads((SCRIPT / meta["file"]).read_text(encoding="utf-8"))
        entries = extract(stem, blob, meta["code_end"], strings, old)
        total += len(entries)
        (BOXES / f"{stem}.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n",
                                            encoding="utf-8", newline="\n")
    print(f"{total} boxes and choice lines in {BOXES}")


if __name__ == "__main__":
    main()
