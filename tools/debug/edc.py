"""Sectors that differ between two disc images, and whether their checksums (EDC and ECC) are right in the second.

    python -X utf8 tools/debug/edc.py OLD.bin NEW.bin        exit 1 when a changed sector has a wrong checksum

An emulator plays a sector with a wrong checksum; a console reads it again and again.
"""
import struct
import sys

import numpy as np

SIZE = 2352


def tables() -> tuple[list[int], np.ndarray, np.ndarray]:
    edc, double = [], np.zeros(256, np.uint8)
    for i in range(256):
        c = i
        for _ in range(8):
            c = c >> 1 ^ (0xD8018001 if c & 1 else 0)
        edc.append(c)
        double[i] = (i << 1 ^ (0x11D if i & 0x80 else 0)) & 0xFF
    halve = np.zeros(256, np.uint8)
    halve[np.arange(256) ^ double] = np.arange(256)
    return edc, double, halve


EDC, DOUBLE, HALVE = tables()


def edc(data: bytes) -> int:
    c = 0
    for b in data:
        c = c >> 8 ^ EDC[(c ^ b) & 0xFF]
    return c


def ecc(data: np.ndarray, major: int, minor: int, mult: int, step: int) -> bytes:
    """P (86, 24, 2, 86) or Q (52, 43, 86, 88) parity of the sector's bytes from the header on."""
    a = np.zeros(major, np.uint8)
    b = np.zeros(major, np.uint8)
    at = (np.arange(major) >> 1) * mult + (np.arange(major) & 1)
    for _ in range(minor):
        v = data[at]
        a, b = DOUBLE[a ^ v], b ^ v
        at = (at + step) % (major * minor)
    a = HALVE[DOUBLE[a] ^ b]
    return a.tobytes() + (a ^ b).tobytes()


def right(sector: bytes) -> bool:
    if sector[18] & 0x20:  # form 2 (sound): an EDC of 0 means none
        stored = struct.unpack_from("<I", sector, 2348)[0]
        return not stored or edc(sector[16:2348]) == stored
    if edc(sector[16:2072]) != struct.unpack_from("<I", sector, 2072)[0]:
        return False
    data = np.frombuffer(b"\0" * 4 + sector[16:], np.uint8)  # mode 2 form 1 counts the header as zeros
    return ecc(data, 86, 24, 2, 86) == sector[2076:2248] and ecc(data, 52, 43, 86, 88) == sector[2248:2352]


def main() -> None:
    old, new = (np.memmap(p, np.uint8, "r") for p in sys.argv[1:3])
    n = min(len(old), len(new)) // SIZE
    changed = [i for lo in range(0, n, 4096) for i in
               lo + np.flatnonzero((old[lo * SIZE:min(lo + 4096, n) * SIZE] != new[lo * SIZE:min(lo + 4096, n) * SIZE]).reshape(-1, SIZE).any(1))]
    wrong = [int(i) for i in changed if not right(new[i * SIZE:(i + 1) * SIZE].tobytes())]
    span = f", sectors {changed[0]}..{changed[-1]}" if changed else ""
    print(f"{len(changed)} sectors differ{span}; {len(wrong)} with a wrong checksum {wrong[:5]}")
    sys.exit(bool(wrong) or len(old) != len(new))


if __name__ == "__main__":
    main()
