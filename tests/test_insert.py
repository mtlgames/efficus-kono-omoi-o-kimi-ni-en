"""The marker text (every box filled) must survive insertion: each script string reads back through its own pointers."""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pytest

import dialogue
import fad
import font
import insert


def test_name_limits():
    """The name entry refuses exactly the names the line lint has no room for."""
    asm = (ROOT / "asm/names.asm").read_text(encoding="utf-8")
    assert [int(re.search(rf"^{n} +equ (\d+)", asm, re.M)[1]) for n in ("NAME_PX", "NAME_PX", "NICK_PX")] == list(font.NAME_PX.values())
    assert font.width("{first}-kun") <= dialogue.NAME_PX and font.width("Yamamoto") <= font.NAME_PX["{last}"]


def test_map_box_lines_are_indented():
    """The map's box starts every line after the first 32 px too far left; the text itself makes up for it."""
    for e in json.loads((ROOT / "script/slps_015_49.json").read_text(encoding="utf-8")):
        if e["group"] == "exe_talk" and "{nl}\u3000\u3000" in e["jp"]:
            assert all(x.startswith("\u3000\u3000") for x in e["en"].split("{nl}")[1:] if x), e["id"]


def test_map_area_names_fit_their_plates():
    """Fixed plates (112, 64, 80 px) around x = 160; asm/engine.asm places each text for its width."""
    script = json.loads((ROOT / "script/slps_015_49.json").read_text(encoding="utf-8"))
    names = [e["en"] for e in script if e["group"] == "map_area"]
    starts = re.findall(r"^    li      a0, (0x\w+) +; 0x\w+, \"(.+)\"", (ROOT / "asm/engine.asm").read_text(encoding="utf-8"), re.M)
    assert [n for _, n in starts] == [names[0], names[2], names[1]]
    for (a0, name), plate in zip(starts, (112, 80, 64), strict=True):
        w = font.width(name)
        assert w <= plate - 6 and abs(int(a0, 16) - 8 + w / 2 - 160) <= 1, name


def test_box_words():
    """The pieces of a box spell its wrapped English and fill its word count exactly; too many name calls are refused."""
    en = "Hey, <name>! You remember the {heart} we promised to look at the stars together, don't you?"
    for n in range(4, 40):
        pieces = dialogue.words(en, "x{nl}", n, 272)
        assert len(pieces) == n and pieces.count("<name>") == 1 and all(pieces)
        assert "".join(pieces) == "{nl}".join(dialogue.wrap(en, 272)) + "{nl}"
        for p in pieces:
            font.encode(p.replace("<name>", ""))  # no tag was cut in two
    assert dialogue.words("Huh?", "x", 4, 272) == ["H", "u", "h", "?"]
    with pytest.raises(ValueError):
        dialogue.words(en, "x{nl}", 2, 272)


@pytest.fixture(scope="module")
def recs(unpacked_disc):
    tree = unpacked_disc[1]
    exe = (tree / "SLPS_015.49").read_bytes()
    return {a: fad.unpack_archive((tree / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
            for a in ("SCENA.FAD", "FILES.FAD")}


def _name(out: bytes, extra: bytes, r: int) -> str:
    off = struct.unpack_from("<i", out[r:r + 3] + (b"\xff" if out[r + 2] & 0x80 else b"\0"))[0]
    src, o = (extra, off - (insert.OVERFLOW - insert.SCRIPT_BASE)) if off < 0 else (out, off)
    s = src[o:src.index(0, o)]
    return "{first}" if s in (b"\x81\x97", b"\x0c") else s.decode("cp932")


def test_script_boxes_cover_every_line_and_read_back(recs):
    """Every 0x43/0x47 word with text is in exactly one box, and an inserted box reads back in order."""
    man = json.loads((insert.SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    script, boxes = insert.load_script(), dialogue.load()
    extra = bytearray()
    for meta in man["scena_scripts"] + man["files_scripts"]:
        stem = meta["file"][:-5]
        blob = recs[meta["archive"]][meta["record"]].entries[meta["entry"]].data
        jp = {r: e["jp"] for e in script[stem] for r in e["refs"] if blob[r + 3] in (0x43, 0x47)}
        at = [o + 4 * i for b in boxes[stem] for o in b["at"] for i in range(b["n"])]
        assert len(at) == len(set(at)), stem
        assert not [r for r in jp.keys() - set(at) if jp[r].replace("{nl}", "").strip("\u3000 ")], stem
        for b in boxes[stem]:  # one name-call target per box: insert.box_words may move the call
            assert len({blob[o:o + 4] for a in b["at"][:1] for o in range(a, a + 4 * b["n"], 4) if blob[o + 3] == 0x52}) < 2
        text = {b["id"]: f"{b['id']} filler " + "<name> " * b["jp"].count("<name>") for b in boxes[stem]
                if b["n"] > 2 * b["jp"].count("<name>")}
        out = insert.insert_script(blob, meta, script[stem], text, extra, boxes[stem])
        assert len(out) <= insert.SCRIPT_END - insert.SCRIPT_BASE, stem
        name = {r: _name(blob, extra, r) for e in script[stem] for r in e["refs"] if blob[r + 3] == 0x42}
        moved = {r for r in name if _name(out, extra, r) != name[r]}
        want = {max(r for r in name if r < b["at"][0]): dialogue.SPEAKERS[b["id"]] for b in boxes[stem] if b["id"] in dialogue.SPEAKERS}
        assert {r: _name(out, extra, r) for r in moved} == want, stem  # only the wrong name tags change
        for b in boxes[stem]:
            if b["id"] in text:
                got = b""
                for r in range(b["at"][-1], b["at"][-1] + 4 * b["n"], 4):
                    if out[r + 3] == 0x52:
                        got += b"<name>"
                        continue
                    off = struct.unpack_from("<i", out[r:r + 3] + (b"\xff" if out[r + 2] & 0x80 else b"\0"))[0]
                    src, o = (extra, off - (insert.OVERFLOW - insert.SCRIPT_BASE)) if off < 0 else (out, off)
                    got += src[o:src.index(0, o)]
                assert got.replace(b"\n", b" ").split() == text[b["id"]].encode().split(), b["id"]


def test_script_strings_read_back(recs):
    man = json.loads((insert.SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    script, text = insert.load_script(), insert.marker()
    extra = bytearray()
    checked = 0
    for meta in man["scena_scripts"] + man["files_scripts"]:
        entries = script[meta["file"][:-5]]
        blob = recs[meta["archive"]][meta["record"]].entries[meta["entry"]].data
        out = insert.insert_script(blob, meta, entries, text, extra)
        # Read buffer 0x80120000: a record past the largest original one overwrites live draw lists.
        assert len(out) <= insert.SCRIPT_END - insert.SCRIPT_BASE, meta["file"]
        for e in entries:
            if e["id"] not in text:
                continue
            want = font.encode(text[e["id"]]) + b"\0"
            for r in e["refs"]:
                off = struct.unpack_from("<i", out[r:r + 3] + (b"\xff" if out[r + 2] & 0x80 else b"\0"))[0]
                at = off - (insert.OVERFLOW - insert.SCRIPT_BASE)
                got = extra[at:at + len(want)] if off < 0 else out[off:off + len(want)]
                assert got == want, e["id"]
                checked += 1
    assert len(extra) <= insert.OVERFLOW_END - insert.OVERFLOW
    assert checked > 30000
