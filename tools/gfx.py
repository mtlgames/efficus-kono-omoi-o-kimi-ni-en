"""Draw the English labels of gfx/labels.tsv onto the FILES.FAD sheets and point the EXE's sprite records at them.

    python -X utf8 tools/gfx.py OUT_DIR     <sheet>_jp.png and <sheet>_en.png of the label areas, in a label palette

A sheet is one 4bpp VRAM image, stored in several archive records: every copy gets the same labels.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fad
import sprites

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "gfx/labels.tsv"
FONT = ROOT / "fonts/FiraSans-Medium.ttf"
# (FILES.FAD record, entry) of every copy
SHEETS = {
    "hud": [(0, 2), (10, 1), (20, 1), (21, 1), (22, 1), (12, 0)],
    "save": [(12, 4), (14, None)],
    "option": [(12, 5), (13, None)],
    "town0": [(4, 0)],
    "town1": [(4, 1)],
    "town2": [(2, 2)],
    "town3": [(3, 3)],
}
# palette indices from background to full ink, and the outline index
STYLES = {
    "option": ([5, 4, 3, 2, 1], 5),
    "save": ([15, 14, 13, 12, 11], 15),
    "button": ([3, 9, 13, 8, 1], None),
    "small": ([0, 4, 3, 1], None),
    "plate": ([None, 13, 15], None),
    "wood": ([None, 3, 4, 5], None),
    "paper": ([1, 3, 5, 6, 7, 9], None),
    "bronze": ([0, 3, 2], None),
    "plaque": ([4, 5, 6, 7, 8, 9], None),
    "pool": ([2, 13, 14, 15], None),
    "arch": ([None, 14, 12], 14),
    "shop": ([2, 3, 4, 5, 6, 7, 8], None),
    "turned": ([2, 3, 4, 5, 6, 7], None),
    "neon": ([None, 13, 11, 10], 15),
    "banner": ([None, 6, 7], None),
    "gate": ([10, 11, 12, 13, 14, 15], None),
    "panel": ([None, 5, 3, 1], 9),
    "bun": ([None, 4, 3, 2], None),
}
# painted over from the sign's own background: the nearest clean pixel of the row, or of the column
OLD_INK = {"wood": (4, 5, 9, 10, 14, 15), "arch": (0, 5, 10, 11, 12, 13, 14), "neon": (0, 10, 11, 12, 13, 14, 15),
           "banner": (6, 7), "bun": (2, 3, 4, 5)}
BY_COLUMN = ("arch", "neon")
TURNED = ("turned", "banner")  # hanging signs, read top to bottom
PLATE_INK = (12, 13, 14, 15)
TITLE_JP = ((186, 21, 262, 32), (130, 90, 252, 106))  # x0, y0, x1, y1
TITLE_EN = ("These feelings, for you...", 13, (122, 89, 156, 20))
PREVIEW ={"hud": (10, 0, 0x7A04), "save": (12, 2, 0x7989), "option": (12, 2, 0x7940)}


def labels() -> list[dict]:
    lines = [x for x in LABELS.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    head = lines[0].split("\t")
    rows = [dict(zip(head, x.split("\t"), strict=True)) for x in lines[1:]]
    for r in rows:
        r["rect"], *r["below"] = (tuple(map(int, p.split(","))) for p in r["rect"].split(";"))
    return rows


def coverage(text: str, size: int, w: int, h: int) -> np.ndarray:
    """0..1 ink per pixel of text, centred on its capitals in w x h."""
    face = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.BASIC)
    left, _, right, _ = face.getbbox(text, anchor="ls")
    top = -face.getbbox("H", anchor="ls")[1]
    if right - left > w:
        raise ValueError(f"{text!r} is {right - left} px, the label holds {w}")
    im = Image.new("L", (w, h))
    ImageDraw.Draw(im).text(((w - right + left) // 2 - left, (h + top) // 2 - ("g" in text and h < 20)), text, 255, face, anchor="ls")
    return np.asarray(im) / 255


def draw(px: np.ndarray, label: dict) -> None:
    x, y, w, h = label["rect"]
    if label["below"]:  # one sign cut into halves kept apart on the sheet
        parts = [px[y:y + h, x:x + w] for x, y, w, h in (label["rect"], *label["below"])]
        whole = np.vstack(parts)
        draw(whole, label | {"rect": (0, 0, w, len(whole)), "below": []})
        for part, new in zip(parts, np.split(whole, np.cumsum([len(p) for p in parts])[:-1])):
            part[:] = new
        return
    area, style = px[y:y + h, x:x + w], label["style"]
    if style == "clear":
        area[:] = 0
        return
    ramp, outline = STYLES[style]
    if style == "button":  # the face inside the bevel
        area = area[3:27, 4:52]
        area[2:-1, 1:] = ramp[0]
        area[1:2, 4:-4] = ramp[0]
    elif style == "plate":  # paint the old strokes over with the nearest clean pixel of the row
        area = area[2:14, 3:-3] if w < 60 else area[1:15, 3:-3]
        for row in area:
            clean = np.flatnonzero(~np.isin(row, PLATE_INK))
            for i in np.flatnonzero(np.isin(row, PLATE_INK)):
                row[i] = row[clean[np.abs(clean - i).argmin()]]
    elif style == "panel":  # letters on a frame: the roof and rails left of the sign repeated, a post every 16 px
        area[:] = np.tile(px[y:y + h, x - 6:x], w // 6 + 1)[:, :w]
        area[:, 4::16] = outline
    elif style in OLD_INK:
        for line in area.T if style in BY_COLUMN else area:
            old = np.isin(line, OLD_INK[style])
            clean = np.flatnonzero(~old)
            for i in np.flatnonzero(old):
                line[i] = line[clean[np.abs(clean - i).argmin()]]
    else:
        area[:] = ramp[0] if outline is None else 0
    if style in TURNED:
        area = np.rot90(area)
    edge = 0 if outline is None else 1
    ink = coverage(label["en"].removeprefix("-"), int(label["size"]), area.shape[1] - 2 * edge, area.shape[0] - 2 * edge)
    ink = np.pad(ink, edge)
    if outline is not None:
        near = np.pad(ink, 1)
        near = np.max([near[1 + j:near.shape[0] - 1 + j, 1 + i:near.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)
        area[near > 0.35] = outline
    level = np.rint(ink * (len(ramp) - 1)).astype(int)
    for n, index in enumerate(ramp[1:], 1):
        area[level == n] = index


def paint(blob: bytes, rows: list[dict]) -> bytes:
    """One stored sheet {u16 x, y, w, h; pixels} with its labels redrawn."""
    x, y, w, h = struct.unpack_from("<4H", blob)
    b = np.frombuffer(blob, np.uint8, w * h * 2, 8).reshape(h, w * 2)
    px = np.stack([b & 15, b >> 4], -1).reshape(h, w * 4)
    for r in rows:
        draw(px, r)
    return blob[:8] + (px[:, ::2] | px[:, 1::2] << 4).astype(np.uint8).tobytes() + blob[8 + w * h * 2:]


def title(blob: bytes) -> bytes:
    """The 16bpp title picture: its katakana reading painted out, its subtitle in English."""
    x, y, w, h = struct.unpack_from("<4H", blob)
    raw = np.frombuffer(blob, "<u2", w * h, 8).reshape(h, w)
    rgb = np.stack([raw >> s & 31 for s in (0, 5, 10)], -1).astype(float)
    for x0, y0, x1, y1 in TITLE_JP:  # blend the clean rows above and below
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        rgb[y0:y1, x0:x1] = rgb[y0 - 1, x0:x1] * (1 - t) + rgb[y1, x0:x1] * t
    text, size, (x0, y0, tw, th) = TITLE_EN
    ink = np.pad(coverage(text, size, tw - 4, th - 4), 2)
    halo = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))) / 255
    area = rgb[y0:y0 + th, x0:x0 + tw]
    for alpha, colour in ((halo, (31, 29, 27)), (ink, (7, 1, 30))):
        area[:] = area * (1 - alpha[..., None]) + np.array(colour) * alpha[..., None]
    c = np.rint(rgb).astype(np.uint16)
    out = c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10 | raw & 0x8000
    return blob[:8] + out.astype("<u2").tobytes() + blob[8 + w * h * 2:]


def repoint(exe: bytearray, row: dict, x0: int, y0: int) -> None:
    where, _, cut = row["record"].partition(" ")
    record, part = where.split(".")
    at = int(record, 16) + 16 * int(part)
    page, clut, *_ = old = sprites.PART.unpack_from(exe, at)
    if not sprites.valid(old):
        raise ValueError(f"no sprite record at {where}")
    x, y, w, h = row["rect"]
    x, y = x0 * 4 + x, y0 + y
    if x % 256 + w > 256:
        raise ValueError(f"{row['en']} crosses a texture page")
    page = page & ~0x1F | x // 256 | y // 256 << 4
    sprites.PART.pack_into(exe, at, page, clut, x % 256, y % 256, w, h, *map(int, row["at"].split(",")))
    if cut:  # the parts after the next one move up, the 0xFFFF end mark included
        end = at + 16
        while struct.unpack_from("<H", exe, end)[0] != 0xFFFF:
            end += 16
        exe[at + 16:end] = exe[at + 32:end + 16]


def apply(exe: bytearray, files: list[fad.FadRecord]) -> int:
    rows = labels()
    for sheet, copies in SHEETS.items():
        mine = [r for r in rows if r["sheet"] == sheet]
        for rec, ent in copies:
            if ent is None:
                files[rec].raw = blob = paint(files[rec].raw, mine)
            else:
                files[rec].entries[ent].data = blob = paint(files[rec].entries[ent].data, mine)
        for r in mine:
            if r["record"] != "-":
                repoint(exe, r, *struct.unpack_from("<2H", blob))
    files[11].entries[0].data = title(files[11].entries[0].data)
    return len(rows)


def main(out: Path) -> None:
    exe = bytearray((ROOT / "work/disc/SLPS_015.49").read_bytes())
    archive = (ROOT / "work/disc/FILES.FAD").read_bytes()
    table = fad.read_table(exe, "FILES.FAD")
    jp, en = (fad.unpack_archive(archive, table, allow_raw=True) for _ in range(2))
    apply(exe, en)
    out.mkdir(parents=True, exist_ok=True)
    for name, files in (("jp", jp), ("en", en)):
        blob = files[11].entries[0].data
        c = np.frombuffer(blob, "<u2", 320 * 240, 8).reshape(240, 320)
        Image.fromarray(np.stack([(c >> s & 31) << 3 for s in (0, 5, 10)], -1).astype(np.uint8)).save(out / f"title_{name}.png")
    for sheet, (rec, ent, clut) in PREVIEW.items():
        c = np.frombuffer(jp[rec].entries[ent].data, "<u2")[((clut >> 6) - 480) * 256 + (clut & 63) * 16:][:16]
        pal = np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3], -1).astype(np.uint8)
        pal[0] = (96, 0, 96)
        rects = [r["rect"] for r in labels() if r["sheet"] == sheet]
        box = min(r[0] for r in rects), min(r[1] for r in rects), max(r[0] + r[2] for r in rects), max(r[1] + r[3] for r in rects)
        for name, files in (("jp", jp), ("en", en)):
            blob = files[SHEETS[sheet][0][0]].entries[SHEETS[sheet][0][1]].data
            w, h = struct.unpack_from("<2H", blob, 4)
            b = np.frombuffer(blob, np.uint8, w * h * 2, 8).reshape(h, w * 2)
            px = np.stack([b & 15, b >> 4], -1).reshape(h, w * 4)
            Image.fromarray(pal[px]).crop(box).save(out / f"{sheet}_{name}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
