"""The EXE's sprite records: which part of which VRAM sheet each label, sign and icon is cut from, and where it is put.

    python -X utf8 tools/sprites.py REC CLUTENTRY OUT.png [--zoom 2] [--page N ..]    every record a FILES.FAD file can draw

A record is a list of 16-byte parts {u16 tpage, u16 clut, s16 u, v, w, h, dx, dy} closed by 0xFFFF; dx, dy count from the
place the code names. The file's palettes (0x4000 bytes loaded to 0x80010000) go to VRAM y 480, 32 rows of 16 x 16 colours.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import fad

ROOT = Path(__file__).resolve().parents[1]
RAM = 0x8009E440 - 0x7EC40  # RAM address = file offset + this
TABLE = (0x6D000, 0x81000)  # file offsets the records lie in
PART = struct.Struct("<HHhhhhhh")


def valid(p: tuple) -> bool:
    tp, clut, u, v, w, h, dx, dy = p
    return tp < 0x20 and 0x7800 <= clut < 0x8000 and 0 <= u < 256 and 0 <= v < 256 and 0 < w <= 256 and 0 < h <= 256 \
        and abs(dx) <= 320 and abs(dy) <= 320


def records(exe: bytes) -> dict[int, list[tuple]]:
    """{file offset: parts} of every record, found from its terminator backwards."""
    out = {}
    for end in range(TABLE[0], TABLE[1], 4):
        if exe[end:end + 2] != b"\xff\xff":
            continue
        parts, o = [], end - 16
        while o >= TABLE[0] and valid(p := PART.unpack_from(exe, o)):
            parts.insert(0, p)
            o -= 16
        if parts:
            out[o + 16] = parts
    return out


class Sheet:
    """The 4bpp pixels and palettes one FILES.FAD record puts into VRAM."""

    def __init__(self, record: fad.FadRecord, clut_entry: int):
        self.images = []
        for e in record.entries:
            if e.dest_addr == 0:
                x, y, w, h = struct.unpack_from("<4H", e.data)
                b = np.frombuffer(e.data, np.uint8, w * h * 2, 8).reshape(h, w * 2)
                self.images.append((x, y, w, h, np.stack([b & 15, b >> 4], -1).reshape(h, w * 4)))
        c = np.frombuffer(record.entries[clut_entry].data, "<u2")
        self.colours = np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3, np.where(c == 0, 0, 255)], -1).astype(np.uint8)

    def part(self, p: tuple) -> Image.Image | None:
        tp, clut, u, v, w, h, *_ = p
        at = ((clut >> 6) - 480) * 256 + (clut & 63) * 16
        pal = self.colours[at:at + 16]
        for x, y, iw, ih, px in self.images:
            X, Y = ((tp & 15) * 64 - x) * 4 + u, (tp >> 4) * 256 - y + v
            if 0 <= X and X + w <= iw * 4 and 0 <= Y and Y + h <= ih and len(pal) == 16:
                return Image.fromarray(pal[px[Y:Y + h, X:X + w]])
        return None

    def draw(self, parts: list[tuple]) -> Image.Image | None:
        images = [self.part(p) for p in parts]
        if not all(images):
            return None
        x0, y0 = min(p[6] for p in parts), min(p[7] for p in parts)
        out = Image.new("RGBA", (max(p[6] + p[4] for p in parts) - x0, max(p[7] + p[5] for p in parts) - y0))
        for p, im in reversed(list(zip(parts, images))):
            out.alpha_composite(im, (p[6] - x0, p[7] - y0))
        return out if out.getbbox() else None


def contact(tiles: list[tuple[str, Image.Image]], width: int = 1500) -> Image.Image:
    x, y, high, pos = 0, 0, 0, []
    for _, im in tiles:
        if x + max(im.width, 36) > width:
            x, y, high = 0, y + high + 13, 0
        pos.append((x, y))
        x, high = x + max(im.width, 36) + 4, max(high, im.height)
    sheet = Image.new("RGB", (width, y + high + 13), (70, 0, 70))
    d = ImageDraw.Draw(sheet)
    for (name, im), (x, y) in zip(tiles, pos):
        d.text((x, y), name, fill="white")
        sheet.paste(im, (x, y + 12), im)
    return sheet


def main(args: list[str]) -> None:
    exe = (ROOT / "work/disc/SLPS_015.49").read_bytes()
    recs = fad.unpack_archive((ROOT / "work/disc/FILES.FAD").read_bytes(), fad.read_table(exe, "FILES.FAD"), allow_raw=True)
    zoom = int(args[args.index("--zoom") + 1]) if "--zoom" in args else 2
    pages = {int(a) for a in args[args.index("--page") + 1:]} if "--page" in args else set(range(32))
    sheet, tiles, seen = Sheet(recs[int(args[0])], int(args[1])), [], set()
    for at, parts in records(exe).items():
        key = tuple(p[:6] for p in parts)
        if key not in seen and {p[0] for p in parts} <= pages and (im := sheet.draw(parts)):
            seen.add(key)
            tiles.append((f"{at:05X}", im.resize((im.width * zoom, im.height * zoom), 0)))
    out = contact(tiles)
    out.save(args[2])
    print(len(tiles), "records,", out.size)


if __name__ == "__main__":
    main(sys.argv[1:])
