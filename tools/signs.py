"""Redraw the Japanese signs painted into the event pictures (EVENT.FAD) and backgrounds (KBG.FAD): gfx/signs.tsv.

    python -X utf8 tools/signs.py OUT_DIR     <picture>_jp.png and <picture>_en.png of every picture in the list

signs.tsv: picture (ev069, kbg019: archive and record), area (polygon holding the old strokes and nothing in front of the
sign), old (colours of the strokes, hex) and near (how far, in RGB, a pixel may be from them and still be a stroke), quad
(corners of the new text: top left, top right, bottom right, bottom left), text ("|" new line), ink (hex).
An event picture is 320x240 at 16 bpp; a background is 320x240 at 8 bpp, columns 224.. stored 32 px further right.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fad

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "gfx/signs.tsv"
FONT = ROOT / "fonts/FiraSans-Medium.ttf"
ARCHIVE = {"ev": "EVENT.FAD", "kbg": "KBG.FAD"}
# redrawn picture -> its 160x120 sepia copy in the credits: FILES[27..36], ten to a sheet (five across, 256 px apart)
STILLS = {"ev102": 32, "ev069": 45, "ev030": 51, "ev116": 62, "ev117": 67}
BIG = 6  # the text is drawn this many times larger, then scaled down


def points(s: str) -> list[tuple[int, int]]:
    return [tuple(map(int, p.split(","))) for p in s.split()]


def colour(s: str) -> np.ndarray:
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)


def signs() -> dict[str, list[dict]]:
    lines = [x for x in LIST.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    head, out = lines[0].split("\t"), {}
    for x in lines[1:]:
        r = dict(zip(head, x.split("\t"), strict=True))
        r["area"], r["quad"] = points(r["area"]), points(r["quad"])
        out.setdefault(r["picture"], []).append(r)
    return out


def where(picture: str) -> tuple[str, int]:
    return ARCHIVE[picture[:-3]], int(picture[-3:])


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    n = int(3 * radius)
    k = np.exp(-(np.arange(-n, n + 1) / radius) ** 2 / 2)
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a.astype(float), k / k.sum(), "same")
    return a


def lettering(quad: list[tuple[int, int]], text: str) -> np.ndarray:
    """0..1 ink per pixel of a 320x240 picture: `text` as large as fits, stretched onto the quad."""
    q = np.array(quad, float)
    w = int(BIG * max(np.hypot(*(q[1] - q[0])), np.hypot(*(q[2] - q[3]))))
    h = int(BIG * max(np.hypot(*(q[3] - q[0])), np.hypot(*(q[2] - q[1]))))
    lines, size = text.split("|"), 4
    while True:
        face = ImageFont.truetype(FONT, size + 1, layout_engine=ImageFont.Layout.BASIC)
        if max(face.getlength(t) for t in lines) > w or len(lines) * (size + 1) * 0.8 > h:
            break
        size += 1
    face = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.BASIC)
    flat = Image.new("L", (w, h))
    step = h / len(lines)
    for i, t in enumerate(lines):
        ImageDraw.Draw(flat).text((w / 2, step * (i + 0.5) + size * 0.35), t, 255, face, anchor="ms", stroke_width=BIG // 5)
    m, v = [], []  # output pixel (big) -> flat pixel
    for (x, y), (fx, fy) in zip(q * BIG, ((0, 0), (w, 0), (w, h), (0, h))):
        m += [[x, y, 1, 0, 0, 0, -fx * x, -fx * y], [0, 0, 0, x, y, 1, -fy * x, -fy * y]]
        v += [fx, fy]
    big = flat.transform((320 * BIG, 240 * BIG), Image.Transform.PERSPECTIVE, np.linalg.solve(m, v), Image.Resampling.BILINEAR)
    return np.asarray(big.resize((320, 240), Image.Resampling.BOX)) / 255


def inside(area: list[tuple[int, int]]) -> np.ndarray:
    im = Image.new("L", (320, 240))
    ImageDraw.Draw(im).polygon(area, 1, 1)
    return np.asarray(im) > 0


def redraw(rgb: np.ndarray, r: dict) -> np.ndarray:
    """The picture (240, 320, 3) with one sign's strokes painted out and its English drawn."""
    zone = inside(r["area"])
    ink = np.zeros((240, 320), bool)
    for c in r["old"].split(","):
        ink |= np.abs(rgb - colour(c)).max(-1) <= int(r["near"])
    ink = np.asarray(Image.fromarray((ink & zone).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
    clean = zone & ~ink
    out = rgb.copy()
    weight = blur(clean, 2.5) + 1e-3 * blur(clean, 9) + 1e-9
    for k in range(3):
        near = (blur(rgb[..., k] * clean, 2.5) + 1e-3 * blur(rgb[..., k] * clean, 9)) / weight
        out[..., k][ink & zone] = near[ink & zone]
    alpha = lettering(r["quad"], r["text"])[..., None] * zone[..., None]
    return out * (1 - alpha) + colour(r["ink"]) * alpha


def words(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, "<u2")


def rgb_of(v: np.ndarray) -> np.ndarray:
    return np.stack([(v >> s & 31) * 8 for s in (0, 5, 10)], -1).astype(float)


def picture(record: fad.FadRecord) -> np.ndarray:
    e = {x.dest_addr: x.data for x in record.entries}
    if len(e) == 1:
        return rgb_of(words(e[0][8:]).reshape(240, 320))
    px = np.frombuffer(e[0], np.uint8, 512 * 256, 8).reshape(256, 512)[:240]
    return rgb_of(words(e[0x80010E00]))[np.hstack([px[:, :224], px[:, 256:352]])]


def store(record: fad.FadRecord, old: np.ndarray, new: np.ndarray) -> None:
    """Write the pixels that changed back into the record's picture entry."""
    entry = next(e for e in record.entries if e.dest_addr == 0)
    y, x = np.nonzero(np.abs(new - old).max(-1) >= 4)
    c = new[y, x]
    if len(record.entries) == 1:
        px = words(entry.data[8:]).reshape(240, 320).copy()
        v = np.clip(np.rint(c / 8), 0, 31).astype(np.uint16)
        px[y, x] = v[:, 0] | v[:, 1] << 5 | v[:, 2] << 10 | px[y, x] & 0x8000
        # 0 is transparent: the darkest visible colour instead
        px[y, x] = np.where(px[y, x] == 0, 0x0421, px[y, x])
    else:
        px = np.frombuffer(entry.data, np.uint8, 512 * 256, 8).reshape(256, 512).copy()
        palette = rgb_of(words(next(e.data for e in record.entries if e.dest_addr == 0x80010E00)))
        used = np.unique(px[:240, :224])  # colours the picture itself uses
        pick = used[np.abs(c[:, None] - palette[used][None]).sum(-1).argmin(1)]
        px[y, np.where(x < 224, x, x + 32)] = pick
    entry.data = entry.data[:8] + px.tobytes() + entry.data[8 + px.nbytes:]


def apply(archive: str, records: list[fad.FadRecord]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Redraw the archive's pictures; returns {picture: (old, new)}."""
    done = {}
    for name, rows in signs().items():
        a, n = where(name)
        if a != archive:
            continue
        old = new = picture(records[n])
        for r in rows:
            new = redraw(new, r)
        store(records[n], old, new)
        done[name] = old, new
    return done


def still(files: list[fad.FadRecord], n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pixels (120, 160) of credits still n, the sepia palette, and the pixels' offsets in the raw record."""
    y, x = np.mgrid[:120, :160]
    at = 8 + (y + n % 10 // 5 * 128) * 1280 + x + n % 5 * 256
    palette = rgb_of(words(files[37].entries[1].data[3 * 512:4 * 512]))
    return np.frombuffer(files[27 + n // 10].raw, np.uint8)[at], palette, at


def credits_stills(files: list[fad.FadRecord], pictures: dict[str, tuple[np.ndarray, np.ndarray]]) -> None:
    """Carry the redrawn signs over to the half-size sepia copies the credits show."""
    for name, n in STILLS.items():
        px, palette, at = still(files, n)
        old, new = (np.c_[p.reshape(120, 2, 160, 2, 3).mean((1, 3)).reshape(-1, 3), np.ones(px.size)] for p in pictures[name])
        sepia = np.linalg.lstsq(old, palette[px].reshape(-1, 3), rcond=None)[0]  # colour picture -> its sepia copy
        moved = np.abs(new - old).max(-1) >= 4
        used = np.unique(px)
        pick = used[np.abs((new[moved] @ sepia)[:, None] - palette[used][None]).sum(-1).argmin(1)]
        blob = np.frombuffer(files[27 + n // 10].raw, np.uint8).copy()
        blob[at.ravel()[moved]] = pick
        files[27 + n // 10].raw = blob.tobytes()


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    exe = (ROOT / "work/disc/SLPS_015.49").read_bytes()
    for a in ARCHIVE.values():
        recs = fad.unpack_archive((ROOT / "work/disc" / a).read_bytes(), fad.read_table(exe, a))
        names = [p for p in signs() if where(p)[0] == a]
        for lang in ("jp", "en"):
            for p in names:
                Image.fromarray(picture(recs[where(p)[1]]).astype(np.uint8)).save(out / f"{p}_{lang}.png")
            if lang == "jp":
                apply(a, recs)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
