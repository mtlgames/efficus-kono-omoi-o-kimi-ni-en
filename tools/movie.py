"""The opening movie (EFFI37K.STR): the logo's katakana reading painted out, its subtitle in English, like the title screen.

    python -X utf8 tools/movie.py MOVIE OUT_DIR [FRAME ...]     <frame>_jp.png and <frame>_en.png (default: a few of each logo)

The logo comes twice. The second time it stands still; the first time it is the same picture, shrinking towards the middle of
the screen behind falling snow. So the old strokes are found once, in what stays the same over the still frames, and that
mask is zoomed for the others. Only the 8x8 blocks that change are encoded again (tools/mdec.py).
"""
from __future__ import annotations

import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import mdec

NAME = "EFFI37K.STR"
FONT = Path(__file__).resolve().parents[1] / "fonts/FiraSans-Medium.ttf"
W, H = 320, 240
MIDDLE = (160.5, 119.5)  # the first logo shrinks towards this point
FIRST, SECOND = range(236, 308), range(1629, 1882)  # frames, numbered from 1
STILL = range(1680, 1841, 10)
OLD = ((186, 72, 276, 88), (124, 151, 264, 170))  # the reading and the subtitle: x0, y0, x1, y1
TEXT, SIZE, AT = "These feelings, for you...", 13, (190, 161)  # AT: middle of the line
INK, HALO = (176, 160, 250), (8, 6, 44)
BIG = 4  # masks and letters are drawn this many times larger, then scaled down


def zoom(frame: int) -> float:
    return 1.164 - 0.00287 * (frame - 248) if frame in FIRST else 1.0


def opacity(frame: int) -> float:
    """How much of the logo is there: it appears and fades (measured against the still frames)."""
    if frame in FIRST:
        return float(np.clip(min((frame - 236) / 5, (307.2 - frame) / 20), 0, 1))
    return float(np.clip(min((frame - 1628.2) / 23.1, 1 - (frame - 1854.2) / 28.5), 0, 1))


def ycc(rgb: tuple[int, int, int]) -> list[float]:
    r, g, b = rgb
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return [y - 128, (b - y) / 1.772, (r - y) / 1.402]


def planes(f: mdec.Frame, boxes=((0, 0, W, H),)) -> list[np.ndarray]:
    """[Y, Cb, Cr] around 0, filled in where a macroblock meets one of the boxes."""
    out = [np.zeros((H, W)), np.zeros((H // 2, W // 2)), np.zeros((H // 2, W // 2))]
    for n in range(0, len(f.blocks), 6):
        x, y = where(n)
        if any(x < x1 and x + 16 > x0 and y < y1 and y + 16 > y0 for x0, y0, x1, y1 in boxes):
            for i in range(6):
                plane, bx, by = place(n + i)
                out[plane][by:by + 8, bx:bx + 8] = mdec.pixels(f.blocks[n + i], f.quant)
    return out


def where(n: int) -> tuple[int, int]:
    """Top left pixel of block n's macroblock."""
    return n // 6 // (H // 16) * 16, n // 6 % (H // 16) * 16


def place(n: int) -> tuple[int, int, int]:
    """(plane, x, y) of block n in the arrays of planes()."""
    x, y = where(n)
    k = n % 6
    return (2 - k, x // 2, y // 2) if k < 2 else (0, x + (k - 2) % 2 * 8, y + (k - 2) // 2 * 8)


def strokes(movie: bytes, index: dict[int, list[int]]) -> np.ndarray:
    """0..1 per pixel: where the still logo has old letters. Snow passes, letters stay: they are bright and blue in most frames."""
    seen = []
    for n in STILL:
        y, cb, _ = planes(mdec.read(movie, index[n]), OLD)
        blue = cb.repeat(2, 0).repeat(2, 1)
        seen.append((y > -108) & (blue > 6) | (y > -85))
    always = np.mean(seen, 0) > 0.7
    mask = np.zeros((H, W), np.uint8)
    for x0, y0, x1, y1 in OLD:
        mask[y0:y1, x0:x1] = always[y0:y1, x0:x1] * 255
    return np.asarray(Image.fromarray(mask).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.7))) / 255


def letters() -> tuple[np.ndarray, np.ndarray]:
    """The English line and the dark rim around it, 0..1, BIG times the screen's size."""
    im = Image.new("L", (W * BIG, H * BIG))
    font = ImageFont.truetype(str(FONT), SIZE * BIG)
    ImageDraw.Draw(im).text((AT[0] * BIG, AT[1] * BIG), TEXT, 255, font, "mm")
    rim = im.filter(ImageFilter.MaxFilter(2 * BIG + 1)).filter(ImageFilter.GaussianBlur(BIG / 2))
    return np.asarray(im) / 255, np.asarray(rim) / 255


def shrink(layer: np.ndarray, s: float) -> np.ndarray:
    """The layer zoomed by s about MIDDLE, at the screen's size."""
    k = layer.shape[1] // W
    (cx, cy), big = MIDDLE, Image.fromarray(np.rint(layer * 255).astype(np.uint8)).resize((W * BIG, H * BIG), Image.BICUBIC if k == 1 else Image.NEAREST)
    a = 1 / s
    im = big.transform((W * BIG, H * BIG), Image.AFFINE,
                       (a, 0, (cx - cx * a) * BIG, 0, a, (cy - cy * a) * BIG), Image.BICUBIC)
    return np.asarray(im.resize((W, H), Image.BOX)) / 255


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    n = int(3 * radius)
    k = np.exp(-(np.arange(-n, n + 1) / radius) ** 2 / 2)
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a, k / k.sum(), "same")
    return a


def redraw(p: list[np.ndarray], frame: int, old: np.ndarray, ink: np.ndarray, rim: np.ndarray) -> list[np.ndarray]:
    s, o = zoom(frame), opacity(frame)
    clear, ink, rim = (shrink(a, s) for a in (old, ink, rim))
    front = np.clip((p[0] - 8) / 25, 0, 1)  # snow in front of the logo: brighter than any old letter
    if frame in FIRST:
        front = np.max([np.roll(front, d, (0, 1)) for d in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0))], 0)
    sky = ((p[0] < -75) & (p[1].repeat(2, 0).repeat(2, 1) < 12)) + 0.001  # what may fill a hole: not snow, not the logo's rim
    out = []
    for i, plane in enumerate(p):
        layers = [a * (1 - front) for a in (clear, 0.8 * o * rim, o * ink)]
        near = sky * np.clip(1 - 1.5 * clear, 0, 1)
        if i:
            *layers, near = (a.reshape(H // 2, 2, W // 2, 2).mean((1, 3)) for a in (*layers, near))
        gone, dark, light = layers
        x = np.zeros_like(plane)
        ys, xs = np.nonzero(gone > 0.01)
        if len(ys):
            pad = 12
            y0, y1, x0, x1 = max(ys.min() - pad, 0), ys.max() + pad, max(xs.min() - pad, 0), xs.max() + pad
            part = np.s_[y0:y1, x0:x1]
            x[part] = blur(plane[part] * near[part], 4) / np.maximum(blur(near[part], 4), 1e-9)
        new = plane * (1 - gone) + x * gone
        for a, colour in ((dark, HALO), (light, INK)):
            c = ycc(colour)[i]
            new = new * (1 - a) + c * a
        out.append(new)
    return out


def boxes(frame: int) -> list[tuple[float, float, float, float]]:
    """Where a frame can change, with room for the filling."""
    s, (cx, cy) = zoom(frame), MIDDLE
    return [(cx + (x0 - cx) * s - 16, cy + (y0 - cy) * s - 16, cx + (x1 - cx) * s + 16, cy + (y1 - cy) * s + 16)
            for x0, y0, x1, y1 in OLD]


def encode(movie: bytes, sectors: list[int], frame: int, layers) -> tuple[bytes, int, mdec.Frame]:
    f = mdec.read(movie, sectors)
    p = planes(f, boxes(frame))
    q = redraw(p, frame, *layers)
    todo = []
    for n in range(len(f.blocks)):
        plane, x, y = place(n)
        part = np.s_[y:y + 8, x:x + 8]
        if abs(q[plane][part] - p[plane][part]).max() > 1:
            todo.append((n, q[plane][part]))
    for least in (0.5, 0.7, 0.9, 1.2, 1.6, 2.2):  # a frame has a fixed number of sectors: drop the faintest detail first
        for n, values in todo:
            f.blocks[n] = mdec.block(values, f.quant, least)
        data, words = mdec.write(f)
        if len(data) <= len(sectors) * mdec.DATA:
            return data, words, f
    raise ValueError(f"frame {frame} does not fit its {len(sectors)} sectors")


_work: tuple = ()


def _start(*args) -> None:
    global _work
    _work = args


def _one(frame: int) -> tuple[int, bytes, int]:
    movie, index, layers = _work
    return frame, *encode(movie, index[frame], frame, layers)[:2]


def translate(movie: bytes) -> bytes:
    """The movie with the English logo. Sectors keep their place; the sector checksums are left to the disc writer."""
    index, out = mdec.frames(movie), bytearray(movie)
    layers = (strokes(movie, index), *letters())
    todo = [n for n in (*FIRST, *SECOND) if n in index and opacity(n) > 0.02]
    with ProcessPoolExecutor(6, initializer=_start, initargs=(movie, index, layers)) as pool:
        for n, data, words in pool.map(_one, todo, chunksize=8):
            for i, s in enumerate(index[n]):
                at = s * mdec.SECTOR + mdec.SUB
                struct.pack_into("<I", out, at + 12, len(data))
                struct.pack_into("<H", out, at + 20, words)
                out[at + mdec.HEAD:at + mdec.HEAD + mdec.DATA] = data[i * mdec.DATA:(i + 1) * mdec.DATA].ljust(mdec.DATA, b"\0")
    return bytes(out)


def picture(p: list[np.ndarray]) -> Image.Image:
    y, cb, cr = p[0] + 128, *(a.repeat(2, 0).repeat(2, 1) for a in p[1:])
    rgb = np.stack([y + 1.402 * cr, y - 0.3437 * cb - 0.7143 * cr, y + 1.772 * cb], -1)
    return Image.fromarray(np.clip(np.rint(rgb), 0, 255).astype(np.uint8))


def main() -> None:
    movie, out = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    index = mdec.frames(movie)
    layers = (strokes(movie, index), *letters())
    for n in [int(a) for a in sys.argv[3:]] or [238, 240, 244, 256, 270, 286, 296, 1634, 1700, 1800, 1866]:
        picture(planes(mdec.read(movie, index[n]))).save(out / f"{n:04d}_jp.png")
        data, _, f = encode(movie, index[n], n, layers)
        picture(planes(f)).save(out / f"{n:04d}_en.png")
        print(n, f"quant {f.quant}, {len(data)} of {len(index[n]) * mdec.DATA} bytes")


if __name__ == "__main__":
    main()
