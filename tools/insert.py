"""Insert English text, the English font and the engine patch into an unpacked disc tree.

Script strings are rebuilt in the space the Japanese pool had, then after the record's own data up to SCRIPT_END;
what still doesn't fit goes to OVERFLOW, shared by all scripts: font cells of kanji English never draws, loaded once at
boot with the font (asm/engine.asm makes the script's 24-bit string offsets signed so they reach it). A second archive
entry can't carry it: records are read to 0x80120000, and past 0x15000 bytes they overwrite live draw lists.
Fixed fields (tables, EXE) are written in place.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
from pathlib import Path

import dialogue
import fad
import font
import gfx
import mdec
import movie
import signs

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
SCRIPT_BASE = 0x801E8000
SCRIPT_END = 0x801FCB10  # end of the largest original record; the stack is above
OVERFLOW, OVERFLOW_END = 0x80105800, 0x80117000  # font cells 1200..1759
PATCHED = ("SLPS_015.49", "SCENA.FAD", "FILES.FAD", *signs.ARCHIVE.values(), movie.NAME)
ARMIPS = ROOT / "tools/armips/armips.exe"


def load_script() -> dict[str, list[dict]]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(SCRIPT.glob("*.json")) if p.stem != "manifest"}


def box_words(blob: bytes, box: dict, en: str) -> list[tuple[int, int, bytes]]:
    """(offset, opcode, string) of each word of a translated box; a 0x52 name call moves to where the English has it."""
    jp = box["jp"].removesuffix("{nl}") if box["id"] in dialogue.MID_LINE else box["jp"]
    pieces = dialogue.words(en, jp, box["n"], dialogue.BOX_PX[box["box"]])
    out = []
    for at in box["at"]:
        calls = [blob[o:o + 4] for o in range(at, at + 4 * box["n"], 4) if blob[o + 3] == 0x52]
        op = 0x47 if box["box"] == "choice" else 0x43
        for i, p in enumerate(pieces):
            name = p == dialogue.NAME
            out.append((at + 4 * i, 0x52 if name else op, calls[0] if name else font.encode(p) + b"\0"))
    return out


def insert_script(blob: bytes, meta: dict, entries: list[dict], text: dict[str, str], extra: bytearray,
                  boxes: list[dict] = ()) -> bytes:
    """Rebuild one bytecode record's strings; what doesn't fit is appended to `extra` (loaded at OVERFLOW).

    `text` holds English by string id and by box id; a box wins over the strings it is made of."""
    if not any(e["id"] in text for e in (*entries, *boxes)):
        return blob
    word = {}  # offset of a script word: (opcode, string bytes; for 0x52 the word itself)
    for e in entries:
        en = text.get(e["id"]) or (e["jp"] if e["jp"] in font.NAME_MAX else None)  # a bare name has no English of its own
        s = font.encode(en) if en else blob[e["offset"]:e["offset"] + e["len"]]
        word |= {r: (blob[r + 3], s + b"\0") for r in e["refs"]}
    for b in boxes:
        if b["id"] in text:
            word |= {o: (op, s) for o, op, s in box_words(blob, b, text[b["id"]])}
        if b["id"] in dialogue.SPEAKERS:
            tag = b["at"][0] - 4
            while blob[tag + 3] not in (0x41, 0x42):  # clear the box, name tag
                tag -= 4
            if len(b["at"]) > 1 or blob[tag + 3] == 0x41:
                raise ValueError(f"{b['id']}: no name tag of its own")
            who = dialogue.SPEAKERS[b["id"]]
            word[tag] = next(word[r] for e in entries if e["jp"] == who for r in e["refs"] if blob[r + 3] == 0x42)
    out = bytearray(blob)
    lo, hi = meta["code_end"], meta["str_end"]
    out[lo:hi] = bytes(hi - lo)
    pools = [[lo, hi], [len(blob), SCRIPT_END - SCRIPT_BASE],
             [OVERFLOW - SCRIPT_BASE + len(extra), OVERFLOW_END - SCRIPT_BASE]]
    placed: dict[bytes, int] = {}
    for r, (op, s) in sorted(word.items(), key=lambda w: -len(w[1][1])):  # longest first, so short ones fill the gaps
        if op == 0x52:
            out[r:r + 4] = s
            continue
        off = placed.get(s)
        if off is None:
            pool = next((p for p in pools if p[0] + len(s) <= p[1]), None)
            if pool is None:
                raise ValueError(f"{meta['file']}: text too long even with the overflow area")
            off = placed[s] = pool[0]
            pool[0] += len(s)
            if off < 0:
                extra += s
            elif off >= len(out):
                out += s
            else:
                out[off:off + len(s)] = s
        struct.pack_into("<I", out, r, op << 24 | off & 0xFFFFFF)
    return bytes(out) + bytes(-len(out) % 4)  # the loader copies words


def insert_fields(blob: bytearray, entries: list[dict], text: dict[str, str]) -> None:
    """Fixed-width fields: write the string and zero the rest of what the Japanese string used."""
    for e in entries:
        if e["id"] not in text:
            continue
        s = font.encode(text[e["id"]], e["slot_len"])
        if len(s) >= e["slot_len"]:
            raise ValueError(f"{e['id']}: {len(s)} bytes, the field holds {e['slot_len'] - 1}")
        o = e["offset"]
        blob[o:o + max(len(s) + 1, e["len"])] = s.ljust(max(len(s) + 1, e["len"]), b"\0")


def size_map_plates(blob: bytearray, entries: list[dict], text: dict[str, str]) -> None:
    """Bits 4-7 of each map label's u16 at 0x100 are its plate width in 16 px units (was: its character count)."""
    for e in entries:
        if e["id"] in text:
            o = 0x100 + 2 * e["index"]
            blob[o] = blob[o] & 0x0F | (font.width(text[e["id"]]) + 15) // 16 << 4


def centred(text: str) -> str:
    """A map label with the spaces before it that put it in the middle of its plate."""
    w = font.width(text)
    return " " * round((-w % 16) / 2 / font.width(" ")) + text


# The kana index under the name-entry tabs (3 columns of 3 rows; the text runs across the empty columns).
NAME_HINT = dict(zip((f"slps:{0x869A0 + 20 * i:05X}" for i in range(9)),
                     ("Choose ABC", "to type.", " ", "Choose OK", "when done.", " ", "L2/R2", "to move.", " ")))


def name_grid(blob: bytearray) -> None:
    """The name-entry letter page: three tables of 19 rows x 5 cells, of which asm/names.asm shows the first 7 rows."""
    pages = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ".ljust(30) + "01234",
             "abcdefghijklmnopqrstuvwxyz".ljust(30) + "56789",
             "-.!?&")
    for off, cells in zip((0xB7, 0x19B, 0x27F), pages):
        wide = "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) for c in cells.ljust(95))
        for r in range(19):
            blob[off + r * 12:off + r * 12 + 12] = wide[r * 5:r * 5 + 5].encode("cp932") + b"\0\0"


def assemble(exe: Path) -> None:
    r = subprocess.run([str(ARMIPS), str(ROOT / "asm/engine.asm"), "-erroronwarning", "-strequ", "OUT",
                        exe.as_posix(), "-equ", "GLYPH_K", str(font.GLYPH_K), "-equ", "WIDTHS",
                        hex(font.WIDTHS)], capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"armips failed:\n{r.stdout}{r.stderr}")


def apply(disc: Path, text: dict[str, str]) -> dict[str, int]:
    """Patch the unpacked tree in place; returns the bytes each script had to put in the overflow area."""
    man = json.loads((SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    script, boxes = load_script(), dialogue.load()
    exe_path = disc / "SLPS_015.49"
    exe = bytearray(exe_path.read_bytes())
    overflow = {}
    extra = bytearray()

    recs = {a: fad.unpack_archive((disc / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
            for a in ("SCENA.FAD", "FILES.FAD")}
    for meta in man["scena_scripts"] + man["files_scripts"]:
        ents = recs[meta["archive"]][meta["record"]].entries
        ent, before = ents[meta["entry"]], len(extra)
        stem = meta["file"][:-5]
        ent.data = insert_script(ent.data, meta, script[stem], text, extra, boxes[stem])
        if len(extra) > before:
            overflow[meta["file"]] = len(extra) - before
    grid = recs["FILES.FAD"][19].entries[45]
    blob = bytearray(grid.data)
    name_grid(blob)
    grid.data = bytes(blob)
    for rec, ent in ((12, 7), (23, 0), (26, 0), (37, 2), (40, 0), (41, 0)):
        e = recs["FILES.FAD"][rec].entries[ent]
        blob = bytearray(e.data)
        insert_fields(blob, script[f"files_{rec:02d}"], text)
        if rec == 40:
            size_map_plates(blob, script["files_40"], text)
            spots = [e for e in script["files_40"] if e["group"] == "map_spot" and e["id"] in text]
            insert_fields(blob, spots, {e["id"]: centred(text[e["id"]]) for e in spots})
        e.data = bytes(blob)
    for rec in (17, 18):
        blob = bytearray(recs["FILES.FAD"][rec].raw)
        insert_fields(blob, script[f"files_{rec}"], text)
        recs["FILES.FAD"][rec].raw = bytes(blob)
    f0 = recs["FILES.FAD"][0].entries
    f0[1].data, bitmap = font.patch_font(f0[1].data, f0[3].data)
    at = OVERFLOW - f0[3].dest_addr
    f0[3].data = bitmap[:at] + bytes(extra) + bitmap[at + len(extra):]

    insert_fields(exe, script["slps_015_49"], text | NAME_HINT)
    gfx.apply(exe, recs["FILES.FAD"])
    for a in signs.ARCHIVE.values():
        recs[a] = fad.unpack_archive((disc / a).read_bytes(), fad.read_table(exe, a))
        pictures = signs.apply(a, recs[a])
        if a == "EVENT.FAD":
            signs.credits_stills(recs["FILES.FAD"], pictures)
    for a, r in recs.items():
        data, table = fad.pack_archive(r)
        (disc / a).write_bytes(data)
        fad.write_table(exe, a, table)
    exe_path.write_bytes(exe)
    assemble(exe_path)
    (disc / movie.NAME).write_bytes(opening((disc / movie.NAME).read_bytes()))
    return overflow


def opening(original: bytes) -> bytes:
    """movie.translate(), kept in work/movie/ until its code or font changes: encoding takes half a minute."""
    key = hashlib.sha1(original)
    for p in (movie.__file__, mdec.__file__, movie.FONT):
        key.update(Path(p).read_bytes())
    cache = ROOT / "work/movie" / f"{key.hexdigest()}.str"
    if not cache.is_file():
        cache.parent.mkdir(parents=True, exist_ok=True)
        for old in cache.parent.glob("*.str"):
            old.unlink()
        part = cache.with_suffix(f".{os.getpid()}")
        part.write_bytes(movie.translate(original))
        part.replace(cache)
    return cache.read_bytes()


CODE = (0x340C, 0x6C424)  # file offsets of the EXE's code


def parts(disc: Path) -> dict[str, str]:
    """Hashes of what a text box on screen depends on: the engine (EXE code, font) and each script's record. tools/tour.py."""
    man = json.loads((SCRIPT / "manifest.json").read_text(encoding="utf-8"))
    exe = (disc / "SLPS_015.49").read_bytes()
    recs = {a: fad.unpack_archive((disc / a).read_bytes(), fad.read_table(exe, a), allow_raw=a == "FILES.FAD")
            for a in ("SCENA.FAD", "FILES.FAD")}
    charset, cells = (recs["FILES.FAD"][0].entries[i] for i in (1, 3))
    glyphs = cells.data[:OVERFLOW - cells.dest_addr] + cells.data[OVERFLOW_END - cells.dest_addr:]
    out = {"engine": hashlib.sha1(exe[CODE[0]:CODE[1]] + charset.data + glyphs).hexdigest()}
    for meta in man["scena_scripts"] + man["files_scripts"]:
        out[meta["file"][:-5]] = hashlib.sha1(recs[meta["archive"]][meta["record"]].entries[meta["entry"]].data).hexdigest()
    return out


def translated() -> dict[str, str]:
    return {e["id"]: e["en"] for es in (*load_script().values(), *dialogue.load().values()) for e in es if e["en"]}


# What a heroine calls the player: the strings behind the script's name calls ("<name>" in a joined line).
CALL_NAME = re.compile(r"\{(first|last|full)\}(クン|くん|君|さん|ちゃん|先輩)?|先輩|お兄ちゃん")
NAME_PX = dialogue.NAME_PX


def box_limits() -> dict[str, int]:
    """{group: width in pixels} from docs/boxes.tsv."""
    rows = [ln.split("\t") for ln in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()]
    return {r[0]: int(r[2]) for r in rows if not r[0].startswith("#")}


def joined_lines() -> list[list[str]]:
    return json.loads((SCRIPT / "manifest.json").read_text(encoding="utf-8"))["joined_lines"]


def marker() -> dict[str, str]:
    """Every string as `id` + filler, as wide as its box (docs/boxes.tsv) and its field allow."""
    px = box_limits()
    share = {}
    for ids in joined_lines():
        n = ids.count("<name>")
        for i in ids:
            share[i] = min(share.get(i, 999), (px["dialogue"] - n * NAME_PX) // max(1, len(ids) - n))
    fill = "The quick brown fox jumps over the lazy dog, "
    fill_px = {ch: font.width(ch) for ch in fill}
    out = {}
    for stem, es in load_script().items():
        tag = "X" if stem.startswith("slps") else stem[0].upper() + stem[6:]
        for e in es:
            if e["status"] == "data" or not e["jp"].strip("\u3000") or e["group"] == "name_grid":
                continue
            if e["en"] and e["group"] == "exe_default_name":
                out[e["id"]] = e["en"]
                continue
            nl = e["jp"].endswith("{nl}")
            s = f"[{tag}:{e['id'].split(':')[1].lstrip('0') or '0'}]"
            if e["group"] == "speaker" or not e["jp"].replace("{nl}", ""):
                s = s[1:-1]
            if e["group"] == "save_title":  # the console's own memory-card screen reads Shift-JIS only
                out[e["id"]] = "".join(chr(ord(c) + 0xFEE0) for c in s)
                continue
            s += "%s" * e["jp"].count("%s")
            limit = NAME_PX if CALL_NAME.fullmatch(e["jp"]) else min(px[e["group"]], share.get(e["id"], 999))
            size = e["slot_len"] - 1 if "slot_len" in e else 999
            w, n = font.width(s), len(font.encode(s)) + nl
            for ch in fill * 2:  # plain letters: one byte each, and their widths add up
                w, n = w + fill_px[ch], n + 1
                if w > limit or n > size:
                    break
                s += ch
            out[e["id"]] = s.rstrip()[:size] + ("{nl}" if nl else "")
    return out
