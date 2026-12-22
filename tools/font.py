"""Proportional English glyphs for the 16x16 4bpp font in FILES.FAD[0], their width table and the text encoder.

One byte per character: ASCII 0x20-0x7E, EXTRA from 0xA0, control codes below 0x20. The glyph of code c is font cell
GLYPH_K + c. Cells from CHARSET_CUT up lose their kanji: the charset table ends there and the width table takes its
tail (asm/engine.asm reads both). docs/re/engine.md has the memory map.
"""
from __future__ import annotations

import re
import struct
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TTF, SIZE = ROOT / "fonts/FiraSans-Medium.ttf", 14
CELL = 128
GLYPH_K = 1760  # cell of code 0: codes 0x20..0xDF use cells 1792..1983 of 2000
CHARSET_CUT = 1780
CHARSET_RAM = 0x8011F000
WIDTHS_OFF = CHARSET_CUT * 2 + 4  # from the start of the charset table, after its 0xFFFF end mark
WIDTHS = CHARSET_RAM + WIDTHS_OFF
CODES = 0xE0
EXTRA = "\u201c\u201d\u2018\u2019\u2026\u2014\u2013é·×°★☆○●→←↑↓♥"  # codes 0xA0..
TAGS = {"{sigh}": 0x07, "{sweat}": 0x08, "{heart}": 0x09, "{nl}": 0x0A,
        "{first}": 0x0C, "{last}": 0x0D, "{full}": 0x0E}
# Two letters in one code, for fixed fields a few bytes too short (encode's `size`); each pair is at most 16 px wide.
PAIRS = ("ch", "ei", "ee", "es", "id", "en", "ti", "al", "ts", "ki", "rt", "st", "il", "li", "ll", "tt", "ir", "ri", "is",
         "te", "re", "er", "ta", "at", "it", "in", "el", "le", "la", "ic", "ct", "fi", "tl", "to", "ar", "io", "ff")
PAIR_CODES = {p: 0xA0 + len(EXTRA) + i for i, p in enumerate(PAIRS)}
assert max(PAIR_CODES.values()) < CODES
CHARS = {chr(c): c for c in range(0x20, 0x7F)} | {ch: 0xA0 + i for i, ch in enumerate(EXTRA)} | {"♪": 0x06}
ICON_PX = 16
NAME_MAX = {"{first}": 8, "{last}": 8, "{full}": 12}  # characters the game stores
NAME_PX = {"{first}": 71, "{last}": 71, "{full}": 96}  # the widest the name entry takes (asm/names.asm)
TOKEN = re.compile(r"\{[a-z]+\}|.", re.S)
SPRINTF_PX = 88  # widest %s the game fills in: a heroine's name with honorific
NUMBER = re.compile(r"(?<=[Dd]ay )%s|%s(?=:00| o'clock)")  # a %s that is a date or an hour: two digits
WIDE = re.compile(r"[\u3000\uff01-\uff5e]")  # still two bytes and 16 px: save titles, the name-entry grid
CURSOR_PX = 6  # width of code 0: how far the name-entry cursor moves over an empty slot


def encode(text: str, size: int | None = None) -> bytes:
    """The bytes of `text`; in a field of `size` bytes (end mark included), with as many PAIRS as it takes to fit."""
    if size is not None:
        over, toks, packed = len(encode(text)) - (size - 1), TOKEN.findall(text), b""
        while toks:
            code = PAIR_CODES.get("".join(toks[:2])) if over > 0 else None
            packed += bytes([code]) if code else encode(toks[0])
            del toks[:2 if code else 1]
            over -= bool(code)
        return packed
    out = bytearray()
    for tok in TOKEN.findall(text):
        if WIDE.fullmatch(tok):
            out += tok.encode("cp932")
            continue
        code = TAGS.get(tok) or CHARS.get(tok)
        if code is None:
            raise ValueError(f"no glyph for {tok!r} in {text!r}")
        out.append(code)
    return bytes(out)


@cache
def glyphs() -> tuple[dict[int, bytes], bytes]:
    """({code: 128-byte cell}, width table)."""
    font = ImageFont.truetype(str(TTF), SIZE, layout_engine=ImageFont.Layout.BASIC)  # the same pixels on every machine
    widths = bytearray(CODES)
    cells = {}
    cmap = {c: ch for ch, c in (CHARS | PAIR_CODES).items() if c >= 0x20}
    for code, ch in cmap.items():
        img = Image.new("L", (16, 16), 0)
        d = ImageDraw.Draw(img)
        # Drawn 1 px in: the box masks nothing left of the pen, but a few letters have a negative left bearing.
        left = max(0, -d.textbbox((0, 0), ch, font)[0])
        d.text((left, -1), ch, 255, font)
        px = img.load()
        cell = bytearray(CELL)
        for y in range(16):
            for x in range(16):
                v = px[x, y] * 5 // 4
                lvl = 0 if v < 40 else 1 if v >= 220 else 2 if v >= 160 else 3 if v >= 100 else 4
                cell[y * 8 + x // 2] |= lvl << (4 * (x & 1))
        cells[code] = bytes(cell)
        widths[code] = min(16, round(font.getlength(ch)) + left)
        if ch in PAIR_CODES and font.getlength(ch) + left > 16.5:
            raise ValueError(f"pair {ch!r} is wider than a font cell")
    widths[0] = CURSOR_PX
    for code in range(0x30, 0x3A):  # digits line up in counters
        widths[code] = max(widths[0x30:0x3A])
    return cells, bytes(widths)


def width(text: str, names: dict[str, str] | None = None) -> int:
    """Pixels the text task advances; a name counts as `names[tag]`, else as its longest possible value."""
    w = glyphs()[1]
    text = NUMBER.sub("00", text)
    n =text.count("%s") * SPRINTF_PX
    for tok in TOKEN.findall(text.replace("%s", "")):
        if tok in NAME_MAX:
            n += sum(w[CHARS[c]] for c in names[tok]) if names else NAME_PX[tok]
        elif tok == "{nl}":
            continue
        elif tok in TAGS or tok == "♪" or WIDE.fullmatch(tok):
            n += ICON_PX
        else:
            n += w[CHARS[tok]]
    return n


def patch_font(charset: bytes, bitmap: bytes) -> tuple[bytes, bytes]:
    """New (FILES[0] entry 1, entry 3) payloads, same sizes."""
    cells, widths = glyphs()
    cs, bm = bytearray(charset), bytearray(bitmap)
    # The letter grid's full stop is one of the cut characters: it takes the cell of the Japanese one, which nothing draws.
    dot, spare = (next(i for i in range(0, len(cs), 2) if cs[i:i + 2] == c.encode("cp932")) for c in "．。")
    cs[spare:spare + 2] = cs[dot:dot + 2]
    bm[spare // 2 * CELL:(spare // 2 + 1) * CELL] = bitmap[dot // 2 * CELL:(dot // 2 + 1) * CELL]
    struct.pack_into("<HH", cs, CHARSET_CUT * 2, 0xFFFF, 0xFFFF)
    end = WIDTHS_OFF + len(widths)
    if end > len(cs):
        raise ValueError("width table runs past the charset table")
    cs[WIDTHS_OFF:end] = widths
    for code, cell in cells.items():
        o = (GLYPH_K + code) * CELL
        bm[o:o + CELL] = cell
    return bytes(cs), bytes(bm)
