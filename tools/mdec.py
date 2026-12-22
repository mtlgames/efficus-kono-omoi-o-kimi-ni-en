"""PlayStation movie frames (MDEC bitstream, version 3): read a frame into blocks, change blocks, write it back.

A .STR as dumpsxiso writes it has 2336-byte sectors: 8 bytes of subheader, then for video 32 bytes of header and 2016 of data.
A frame is 16x16 macroblocks, column by column, each of six 8x8 blocks: Cr, Cb, then Y top left, top right, bottom left,
bottom right. A block is its DC (stored as the difference from the last one of its colour) and the bits of its AC codes, kept
as they are: a block nobody touches comes out bit for bit the same.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

import numpy as np

SECTOR, SUB, HEAD, DATA = 2336, 8, 32, 2016
VIDEO = 0x0160  # first word of a video sector's header
MAGIC = 0x3800
EOB = "10"
ESCAPE = "000001"

# MPEG-1 table B.14: run, level, code without its sign bit
AC = [(int(r), int(lv), code) for r, lv, code in (x.split(",") for x in """
0,1,11 1,1,011 0,2,0100 2,1,0101 0,3,00101 3,1,00111 4,1,00110 1,2,000110 5,1,000111 6,1,000101 7,1,000100 0,4,0000110
2,2,0000100 8,1,0000111 9,1,0000101 0,5,00100110 0,6,00100001 1,3,00100101 3,2,00100100 10,1,00100111 11,1,00100011
12,1,00100010 13,1,00100000 0,7,0000001010 1,4,0000001100 2,3,0000001011 4,2,0000001111 5,2,0000001001 14,1,0000001110
15,1,0000001101 16,1,0000001000 0,8,000000011101 0,9,000000011000 0,10,000000010011 0,11,000000010000 1,5,000000011011
2,4,000000010100 3,3,000000011100 4,3,000000010010 6,2,000000011110 7,2,000000010101 8,2,000000010001 17,1,000000011111
18,1,000000011010 19,1,000000011001 20,1,000000010111 21,1,000000010110 0,12,0000000011010 0,13,0000000011001
0,14,0000000011000 0,15,0000000010111 1,6,0000000010110 1,7,0000000010101 2,5,0000000010100 3,4,0000000010011
5,3,0000000010010 9,2,0000000010001 10,2,0000000010000 22,1,0000000011111 23,1,0000000011110 24,1,0000000011101
25,1,0000000011100 26,1,0000000011011 0,16,00000000011111 0,17,00000000011110 0,18,00000000011101 0,19,00000000011100
0,20,00000000011011 0,21,00000000011010 0,22,00000000011001 0,23,00000000011000 0,24,00000000010111 0,25,00000000010110
0,26,00000000010101 0,27,00000000010100 0,28,00000000010011 0,29,00000000010010 0,30,00000000010001 0,31,00000000010000
0,32,000000000011000 0,33,000000000010111 0,34,000000000010110 0,35,000000000010101 0,36,000000000010100
0,37,000000000010011 0,38,000000000010010 0,39,000000000010001 0,40,000000000010000 1,8,000000000011111
1,9,000000000011110 1,10,000000000011101 1,11,000000000011100 1,12,000000000011011 1,13,000000000011010
1,14,000000000011001 1,15,0000000000010011 1,16,0000000000010010 1,17,0000000000010001 1,18,0000000000010000
6,3,0000000000010100 11,2,0000000000011010 12,2,0000000000011001 13,2,0000000000011000 14,2,0000000000010111
15,2,0000000000010110 16,2,0000000000010101 27,1,0000000000011111 28,1,0000000000011110 29,1,0000000000011101
30,1,0000000000011100 31,1,0000000000011011""".split())]
WRITE = {(r, lv): c for r, lv, c in AC}
DC_C = ["00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"]  # size of the difference, Cr and Cb
DC_Y = ["100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"]  # the same for Y
PEEK = 17  # longest AC code and its sign

ZIGZAG = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21,
                   28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61,
                   54, 47, 55, 62, 63])
QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29,
                  34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69, 27,
                  29, 35, 38, 46, 56, 69, 83], float)
DCT = np.array([[np.sqrt((1 if k == 0 else 2) / 8) * np.cos((2 * n + 1) * k * np.pi / 16) for n in range(8)] for k in range(8)])


def _reader() -> list:
    table = [None] * (1 << PEEK)
    codes = [(EOB, None)] + [(c + s, len(c) + 1) for _, _, c in AC for s in "01"] + [(ESCAPE, 0)]
    for code, n in codes:
        lo = int(code, 2) << PEEK - len(code)
        for i in range(lo, lo + (1 << PEEK - len(code))):
            table[i] = n
    return table


READ = _reader()  # next PEEK bits -> length of the AC code, 0 an escape, None the end of the block
BAD = {i for i in range(1 << PEEK) if READ[i] is None and i >> PEEK - 2 != 0b10}


@dataclass
class Block:
    dc: int
    ac: str  # the bits of the AC codes, without the end mark


@dataclass
class Frame:
    sectors: list[int]  # numbers in the file
    quant: int
    width: int
    height: int
    blocks: list[Block]
    tail: str  # the bits after the last block


def frames(movie: bytes) -> dict[int, list[int]]:
    """Frame number (from 1) -> its sectors."""
    out: dict[int, list[int]] = {}
    for i in range(len(movie) // SECTOR):
        kind, _, _, _, number = struct.unpack_from("<4HI", movie, i * SECTOR + SUB)
        if kind == VIDEO:
            out.setdefault(number, []).append(i)
    return out


def _bits(data: bytes) -> tuple[bytes, str]:
    big = np.frombuffer(data, "<u2").astype(">u2").tobytes()
    return big + b"\0" * 4, bin(int.from_bytes(b"\1" + big, "big"))[3:]


def read(movie: bytes, sectors: list[int]) -> Frame:
    at = sectors[0] * SECTOR + SUB
    used, width, height, _, magic, quant, version = struct.unpack_from("<I6H", movie, at + 12)
    if (magic, version) != (MAGIC, 3):
        raise ValueError(f"not a version 3 frame: magic {magic:04X}, version {version}")
    data = b"".join(movie[s * SECTOR + SUB + HEAD:s * SECTOR + SUB + HEAD + DATA] for s in sectors)[:used]
    big, bits = _bits(data)
    pos, last, blocks = 64, [0, 0, 0], []
    for n in range(width // 16 * (height // 16) * 6):
        colour = min(n % 6, 2)
        size = next(i for i, c in enumerate(DC_C if colour < 2 else DC_Y) if bits.startswith(c, pos))
        pos += len((DC_C if colour < 2 else DC_Y)[size])
        if size:
            v = int(bits[pos:pos + size], 2)
            last[colour] += 4 * (v if v >> size - 1 else v - (1 << size) + 1)
            pos += size
        start = pos
        while True:
            peek = int.from_bytes(big[pos >> 3:(pos >> 3) + 4], "big") >> 32 - PEEK - (pos & 7) & (1 << PEEK) - 1
            step = READ[peek]
            if step is None:
                break
            pos += step or len(ESCAPE) + 16
        if peek in BAD or pos > len(bits):
            raise ValueError(f"block {n}: no such code at bit {pos}")
        blocks.append(Block(last[colour], bits[start:pos]))
        pos += len(EOB)
    return Frame(sectors, quant, width, height, blocks, bits[pos:])


def codes(ac: str) -> list[tuple[int, int]]:
    """(run, level) of a block's AC codes."""
    out, pos = [], 0
    while pos < len(ac):
        if ac.startswith(ESCAPE, pos):
            word = int(ac[pos + 6:pos + 22], 2)
            out.append((word >> 10, (word & 1023 ^ 512) - 512))
            pos += 22
            continue
        n = READ[int(ac[pos:pos + PEEK].ljust(PEEK, "0"), 2)]
        run, level = READ_PAIR[ac[pos:pos + n - 1]]
        out.append((run, -level if ac[pos + n - 1] == "1" else level))
        pos += n
    return out


READ_PAIR = {c: (r, lv) for r, lv, c in AC}


def pixels(b: Block, quant: int) -> np.ndarray:
    """The block's 8x8 values around 0 (Y: -128 is black)."""
    z, i = np.zeros(64), 0
    z[0] = b.dc * QUANT[0]
    for run, level in codes(b.ac):
        i += run + 1
        z[i] = level * quant * QUANT[i] / 8
    grid = np.zeros(64)
    grid[ZIGZAG] = z
    return DCT.T @ grid.reshape(8, 8) @ DCT


def block(values: np.ndarray, quant: int, least: float = 0.5) -> Block:
    """The block that shows these 8x8 values; an AC level smaller than `least` becomes 0."""
    z = (DCT @ values @ DCT.T).ravel()[ZIGZAG]
    # the DC difference is stored in steps of 4: a DC that is a multiple of 4 fits any neighbour
    dc = int(np.clip(4 * np.round(z[0] / QUANT[0] / 4), -512, 508))
    level = z * 8 / (quant * QUANT)
    level = np.where(abs(level) < least, 0, np.round(level)).astype(int)
    if abs(level[1:]).max() > 511:
        raise ValueError("an AC level does not fit: raise the frame's quant")
    ac, run = [], 0
    for lv in level[1:]:
        if not lv:
            run += 1
            continue
        code = WRITE.get((run, abs(int(lv))))
        ac.append(code + "01"[lv < 0] if code else f"{ESCAPE}{run << 10 | int(lv) & 1023:016b}")
        run = 0
    return Block(dc, "".join(ac))


def write(f: Frame) -> tuple[bytes, int]:
    """(the frame's data, the count of 32-bit words the decoder expects)."""
    out, last, count = [], [0, 0, 0], 0
    for n, b in enumerate(f.blocks):
        colour = min(n % 6, 2)
        diff, rest = divmod(b.dc - last[colour], 4)
        if rest:
            raise ValueError(f"block {n}: DC {b.dc} is not a multiple of 4 away from {last[colour]}")
        last[colour] = b.dc
        size = abs(diff).bit_length()
        out += [(DC_C if colour < 2 else DC_Y)[size], f"{diff if diff > 0 else diff + (1 << size) - 1:0{size}b}" if size else "",
                b.ac, EOB]
        count += 2 + len(codes(b.ac))
    words = (count + 63) // 64 * 32  # two codes to a word, rounded up to 32 words
    bits = "".join(out)
    return struct.pack("<4H", words, MAGIC, f.quant, 3) + _pack(bits, f.tail), words


def _pack(bits: str, tail: str) -> bytes:
    bits += tail[:10]  # the end-of-frame code
    bits += "0" * (-len(bits) % 32)
    return np.frombuffer(int(bits, 2).to_bytes(len(bits) // 8, "big"), ">u2").astype("<u2").tobytes()
