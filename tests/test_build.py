"""The built English disc against the dump, file by file and record by record: only what the build means to write changes."""
from __future__ import annotations

import filecmp
import json
import re
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build as disc_build
import dialogue
import fad
import font
import gfx
import insert
import mdec
import movie
import romdiff
import signs
import sprites

EXE_BASE = 0x8001F800  # RAM address of file offset 0
CODE = (0x340C, 0x6C424)  # file offsets of the EXE's code; before and after it is data
JP = re.compile("[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]")
# Japanese strings that stay in the build because the game never draws them.
KEPT = {
    # The phone code builds these three with sprintf from slps:01F64, :01F84 and :01FA0 into 0x800D4DF8 and draws that.
    "files_18:1146C", "files_18:11520", "files_18:1158C",
}


@pytest.fixture(scope="module")
def disc():
    if not list((ROOT / "rom").glob("*.bin")):
        pytest.skip("no dump in rom/")
    with tempfile.TemporaryDirectory(prefix="efficus_test_") as tmp:
        work = Path(tmp)
        out, cue, _ = disc_build.build(out_bin=work / "en.bin", work_dir=work / "src")
        disc_build.unpack_disc(cue, work / "new")
        out.unlink()
        d = SimpleNamespace(src=work / "src", new=work / "new")
        for name, folder in (("jp", d.src / "pristine"), ("en", d.new / "disc")):
            exe = (folder / "SLPS_015.49").read_bytes()
            recs = {a: fad.unpack_archive((folder / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
                    for a in ("SCENA.FAD", "FILES.FAD", *signs.ARCHIVE.values())}
            setattr(d, name, SimpleNamespace(exe=exe, recs=recs))
        d.man = json.loads((insert.SCRIPT / "manifest.json").read_text(encoding="utf-8"))
        d.script, d.boxes, d.text = insert.load_script(), dialogue.load(), insert.translated()
        d.hooks = hook_spans(work, len(d.jp.exe))
        yield d


def hook_spans(work: Path, size: int) -> list[tuple[int, int]]:
    """File ranges the assembler writes: the bytes it changes in an image of zeros or in one of FFs."""
    hit = bytearray(size)
    for fill in (0, 0xFF):
        image = work / f"blank_{fill:02x}.exe"
        image.write_bytes(bytes([fill]) * size)
        insert.assemble(image)
        for i, b in enumerate(image.read_bytes()):
            hit[i] |= b != fill
    return [m.span() for m in re.finditer(b"\x01+", hit)]


def differences(old: bytes, new: bytes, allowed: list[tuple[int, int]]) -> list[str]:
    return romdiff.check(old, new, [range(a, b) for a, b in allowed], [])[0]


def slots(entries: list[dict]) -> list[tuple[int, int]]:
    return [(e["offset"], e["offset"] + e["slot_len"]) for e in entries]


def test_other_files_are_untouched(disc):
    names = sorted(p.relative_to(disc.src / "disc") for p in (disc.src / "disc").rglob("*") if p.is_file())
    assert names == sorted(p.relative_to(disc.new / "disc") for p in (disc.new / "disc").rglob("*") if p.is_file())
    for n in names:  # the patched files too: what was packed is what a player's console reads
        if n.name == movie.NAME:  # the disc writer puts in the checksums of the changed sectors
            a, b = (np.fromfile(d / "disc" / n, np.uint8).reshape(-1, mdec.SECTOR)[:, :mdec.SUB + mdec.HEAD + mdec.DATA]
                    for d in (disc.src, disc.new))
            assert (a == b).all(), n
        else:
            assert filecmp.cmp(disc.src / "disc" / n, disc.new / "disc" / n, shallow=False), n
    changed = [str(n) for n in names if (disc.src / "pristine" / n).is_file()]
    assert sorted(changed) == sorted(insert.PATCHED)


def test_movie_changes_only_the_logo_frames(disc):
    old, new = ((d / movie.NAME).read_bytes() for d in (disc.src / "pristine", disc.new / "disc"))
    index = mdec.frames(old)
    logo = {s for n in (*movie.FIRST, *movie.SECOND) for s in index.get(n, ())}
    a, b = (np.frombuffer(d, np.uint8).reshape(-1, mdec.SECTOR) for d in (old, new))
    assert set(np.flatnonzero((a != b).any(1))) <= logo
    for n in (1, 250, 700, 1700, 1881):  # an unedited frame is written back bit for bit
        f = mdec.read(old, index[n])
        raw = b"".join(old[s * mdec.SECTOR + 40:s * mdec.SECTOR + 40 + mdec.DATA] for s in f.sectors)
        assert mdec.write(f)[0] == raw[:len(mdec.write(f)[0])]
    for n in (244, 270, 1640, 1800, 1870):  # the edited ones decode, and only near the logo's small print do they differ
        p, q = (movie.planes(mdec.read(d, index[n]))[0] for d in (old, new))
        ys, xs = np.nonzero(abs(p - q) > 1)
        inside = np.zeros(len(ys), bool)
        for x0, y0, x1, y1 in movie.boxes(n):
            inside |= (xs >= x0 - 48) & (xs < x1 + 48) & (ys >= y0 - 16) & (ys < y1 + 16)
        assert len(ys) and inside.all(), n


def test_exe_changes_only_text_tables_and_hooks(disc):
    allowed = slots(disc.script["slps_015_49"]) + disc.hooks
    for a in ("SCENA.FAD", "FILES.FAD"):
        off, count = fad.ARCHIVE_TABLES[a]
        allowed.append((off, off + 4 * count))
    for row in gfx.labels():
        if row["record"] != "-":
            where, _, cut = row["record"].partition(" ")
            record, part = where.split(".")
            at = int(record, 16) + 16 * int(part)
            size = sprites.PART.size
            allowed.append((at, at + size))
            if cut:  # the next part is dropped, the rest of the record moves up
                end = next(o for o in range(at, len(disc.jp.exe), size) if disc.jp.exe[o:o + 2] == b"\xff\xff")
                assert disc.en.exe[at + size:end] == disc.jp.exe[at + 2 * size:end + size]
                allowed.append((at + size, end))
    for a in signs.ARCHIVE.values():  # pictures are redrawn in place: their sectors stay where they were
        assert fad.read_table(disc.jp.exe, a) == fad.read_table(disc.en.exe, a)
    assert not differences(disc.jp.exe, disc.en.exe, allowed)
    for a, b in disc.hooks:
        assert CODE[0] <= a and b <= CODE[1], f"hook at {a:X} is outside the code"


def test_nothing_jumps_into_a_hook(disc):
    """No branch, call or pointer left from the original lands past the first word of code the patch replaced."""
    inside = {EXE_BASE + o for a, b in disc.hooks for o in range(a & ~3, b, 4)}
    entry = {EXE_BASE + (a & ~3) for a, _ in disc.hooks}
    bad = []
    for o in range(0x800, len(disc.en.exe) - 3, 4):
        pc, w = EXE_BASE + o, struct.unpack_from("<I", disc.en.exe, o)[0]
        if pc in inside:
            continue
        op = w >> 26
        if not CODE[0] <= o < CODE[1]:
            to = w
        elif op in (2, 3):
            to = pc & 0xF0000000 | (w & 0x3FFFFFF) << 2
        elif op in (1, 4, 5, 6, 7):
            to = pc + 4 + ((w & 0xFFFF ^ 0x8000) - 0x8000) * 4
        else:
            continue
        if to in inside - entry:
            bad.append(f"{pc:08X} -> {to:08X}")
    assert not bad


def test_records_change_only_text_and_labels(disc):
    man, allowed = disc.man, {}
    for meta in man["scena_scripts"] + man["files_scripts"]:
        stem = meta["file"][:-5]
        words = {r for e in disc.script[stem] for r in e["refs"]}
        words |= {o + 4 * i for b in disc.boxes[stem] for o in b["at"] for i in range(b["n"])}
        assert max(words) < meta["code_end"], stem
        allowed[meta["archive"], meta["record"], meta["entry"]] = \
            [(r, r + 4) for r in words] + [(meta["code_end"], meta["str_end"]), (meta["size"], insert.SCRIPT_END - insert.SCRIPT_BASE)]
    scripts = set(allowed)
    for name, meta in man["files_tables"].items():
        allowed["FILES.FAD", meta["record"], meta["entry"]] = slots(disc.script[name[:-5]]) if name != "files_19.json" else \
            [(o + r * 12, o + r * 12 + 12) for o in (0xB7, 0x19B, 0x27F) for r in range(19)]
    allowed["FILES.FAD", 40, 0] += [(0x100, 0x100 + 2 * man["files_tables"]["files_40.json"]["count"])]
    stop = struct.unpack(f"<{font.CHARSET_CUT}H", disc.jp.recs["FILES.FAD"][0].entries[1].data[:font.CHARSET_CUT * 2]).index(
        struct.unpack("<H", "。".encode("cp932"))[0])
    allowed["FILES.FAD", 0, 1] = [(stop * 2, stop * 2 + 2), (font.CHARSET_CUT * 2, font.WIDTHS_OFF + font.CODES)]
    cells = disc.jp.recs["FILES.FAD"][0].entries[3].dest_addr
    allowed["FILES.FAD", 0, 3] = [(stop * font.CELL, (stop + 1) * font.CELL),
                                  (insert.OVERFLOW - cells, insert.OVERFLOW_END - cells),
                                  ((font.GLYPH_K + 0x20) * font.CELL, (font.GLYPH_K + font.CODES) * font.CELL)]
    rows = gfx.labels()
    for sheet, copies in gfx.SHEETS.items():
        for rec, ent in copies:
            r = disc.jp.recs["FILES.FAD"][rec]
            stride = struct.unpack_from("<H", r.raw if ent is None else r.entries[ent].data, 4)[0] * 2
            allowed["FILES.FAD", rec, ent] = [
                (8 + line * stride + x // 2, 8 + line * stride + (x + w + 1) // 2)
                for row in rows if row["sheet"] == sheet for x, y, w, h in (row["rect"], *row["below"]) for line in range(y, y + h)]
    x, y, w, h = gfx.TITLE_EN[2]
    allowed["FILES.FAD", 11, 0] = [(8 + (line * 320 + x0) * 2, 8 + (line * 320 + x1) * 2)
                                   for x0, y0, x1, y1 in (*gfx.TITLE_JP, (x, y, x + w, y + h)) for line in range(y0, y1)]
    for name, rows in signs.signs().items():
        archive, rec = signs.where(name)
        entries = disc.jp.recs[archive][rec].entries
        n = next(i for i, e in enumerate(entries) if e.dest_addr == 0)
        ys, xs = np.nonzero(np.any([signs.inside(r["area"]) for r in rows], 0))
        at = (ys * 320 + xs) * 2 if len(entries) == 1 else ys * 512 + np.where(xs < 224, xs, xs + 32)
        allowed[archive, rec, n] = [(8 + int(o), 8 + int(o) + (2 if len(entries) == 1 else 1)) for o in at]
        if name in signs.STILLS:
            still = signs.STILLS[name]
            at = np.unique(signs.still(disc.jp.recs["FILES.FAD"], still)[2][ys // 2, xs // 2])
            allowed.setdefault(("FILES.FAD", 27 + still // 10, None), []).extend((int(o), int(o) + 1) for o in at)
    seen = set()
    for archive, old in disc.jp.recs.items():
        new = disc.en.recs[archive]
        assert len(old) == len(new)
        for i, (a, b) in enumerate(zip(old, new)):
            assert a.is_raw == b.is_raw, (archive, i)
            if a.is_raw:
                leaves = [(None, a.raw, b.raw)]
            else:
                assert [e.dest_addr for e in a.entries] == [e.dest_addr for e in b.entries], (archive, i)
                leaves = [(n, p.data, q.data) for n, (p, q) in enumerate(zip(a.entries, b.entries))]
            for n, p, q in leaves:
                key = archive, i, n
                assert not differences(p, q, allowed.get(key, [])), key
                assert len(p) == len(q) or key in scripts, key
                if p != q:
                    seen.add(key)
    assert seen == set(allowed), "a record the build should write is unchanged"


def test_every_field_holds_its_english(disc):
    """No table skipped: each fixed field with English reads back as that English."""
    fields = 0
    text = disc.text | insert.NAME_HINT
    for stem, blob in [("slps_015_49", disc.en.exe)] + [
            (name[:-5], r.raw if m["entry"] is None else r.entries[m["entry"]].data)
            for name, m in disc.man["files_tables"].items() for r in [disc.en.recs["FILES.FAD"][m["record"]]]]:
        for e in disc.script[stem]:
            if e["group"] == "name_grid":
                continue
            if e["id"] not in text:
                assert e["id"] in KEPT or not JP.search(e["jp"]), f"{e['id']} is still Japanese: {e['jp']}"
                continue
            en = insert.centred(text[e["id"]]) if e["group"] == "map_spot" else text[e["id"]]
            want = font.encode(en, e["slot_len"]) + b"\0"
            assert blob[e["offset"]:e["offset"] + len(want)] == want, e["id"]
            fields += 1
    assert fields > 1000
    names = [text[e["id"]].encode() for e in disc.script["slps_015_49"] if e["group"] == "exe_default_name"]
    block = b"".join(n.ljust(size, b"\0") for n, size in zip(names, font.NAME_MAX.values(), strict=True))
    assert block in disc.en.exe, "asm/names.asm: default_names differs from the script"


def test_every_letter_of_the_name_grid_shows(disc):
    charset, bitmap = (disc.en.recs["FILES.FAD"][0].entries[i].data for i in (1, 3))
    known = [charset[i:i + 2] for i in range(0, font.CHARSET_CUT * 2, 2)]
    grid = disc.en.recs["FILES.FAD"][19].entries[45].data
    letters = {grid[o + r * 12 + i:o + r * 12 + i + 2] for o in (0xB7, 0x19B, 0x27F) for r in range(7) for i in range(0, 10, 2)}
    letters.discard("\u3000".encode("cp932"))
    assert len(letters) == 26 * 2 + 10 + 5
    for c in letters:
        cell = known.index(c)
        assert any(bitmap[cell * font.CELL:(cell + 1) * font.CELL]), c.decode("cp932")


def test_day_ordinal(disc):
    """The booking lines' hook turns the day's one or two Shift-JIS digits into 1st .. 31st, then goes on to sprintf."""
    uc = pytest.importorskip("unicorn")
    from unicorn import mips_const as reg
    hooks = {struct.unpack_from("<I", disc.en.exe, a - EXE_BASE)[0] for a in (0x800579C8, 0x80057D74)}
    assert len(hooks) == 1
    start, buf = 0x80000000 | (hooks.pop() & 0x3FFFFFF) << 2, 0x80180000
    for day in range(1, 32):
        cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32 | uc.UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(EXE_BASE & 0x1FFFFFFF, disc.en.exe)
        cpu.mem_write(buf & 0x1FFFFFFF, b"".join(bytes((0x82, 0x4F + int(c))) for c in str(day)) + b"\0")
        cpu.reg_write(reg.UC_MIPS_REG_A2, buf)
        cpu.emu_start(start, 0x8006FB20, count=100)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) & 0xFFFFFFFF == 0x8006FB20
        end = "th" if 10 < day < 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        got = bytes(cpu.mem_read(buf & 0x1FFFFFFF, 8)).split(b"\0")[0]
        assert got.decode("cp932") == str(day).translate({48 + i: 0xFF10 + i for i in range(10)}) + end


def test_scripts_draw_no_japanese(disc):
    """Every string a script word points at is English, and its two-byte characters still have their glyph."""
    charset = disc.en.recs["FILES.FAD"][0].entries[1].data
    glyph = {struct.pack("<H", c): i for i, c in enumerate(struct.unpack_from(f"<{font.CHARSET_CUT}H", charset))}
    lost = (insert.OVERFLOW - disc.en.recs["FILES.FAD"][0].entries[3].dest_addr) // font.CELL  # first overwritten cell
    cells = disc.en.recs["FILES.FAD"][0].entries[3]
    extra = cells.data[insert.OVERFLOW - cells.dest_addr:insert.OVERFLOW_END - cells.dest_addr]
    drawn = 0
    for meta in disc.man["scena_scripts"] + disc.man["files_scripts"]:
        blob = disc.en.recs[meta["archive"]][meta["record"]].entries[meta["entry"]].data
        for o in range(0, meta["code_end"], 4):
            w = struct.unpack_from("<I", blob, o)[0]
            if w >> 24 not in (0x42, 0x43, 0x47):
                continue
            off = (w & 0xFFFFFF ^ 0x800000) - 0x800000
            src, at = (blob, off) if off >= 0 else (extra, off - (insert.OVERFLOW - insert.SCRIPT_BASE))
            where = f"{meta['file']} word {o:X}"
            assert 0 <= at < len(src), where
            assert off < 0 or off >= meta["code_end"], where
            s = src[at:src.index(0, at)]
            i = 0
            while i < len(s):
                if 0x81 <= s[i] < 0xA0 or s[i] >= 0xE0:
                    pair = s[i:i + 2]
                    assert not JP.search(pair.decode("cp932")), f"{where}: {s.hex(' ')}"
                    assert pair not in (b"\x81\x97", b"\x81\x8f", b"\x81\x84"), f"{where}: two-byte player name"
                    assert glyph[pair] < lost, f"{where}: the glyph of {pair.decode('cp932')} is overwritten"
                    i += 2
                else:
                    i += 1
            drawn += 1
    assert drawn > 50000
