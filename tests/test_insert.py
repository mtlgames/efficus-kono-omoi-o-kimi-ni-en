"""The marker text (every box filled) must survive insertion: each script string reads back through its own pointers."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fad
import font
import insert


def test_script_strings_read_back():
    man = json.loads((insert.SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    script, text = insert.load_script(), insert.marker()
    exe = (ROOT / "work/disc/SLPS_015.49").read_bytes()
    recs = {a: fad.unpack_archive((ROOT / "work/disc" / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
            for a in ("SCENA.FAD", "FILES.FAD")}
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
