"""Compact MIPS listing of SLPS_015.49 for recon: globals resolved, nops dropped, short addresses.

    python -X utf8 tools/debug/lst.py START [END|+COUNT]      listing (END defaults to the function's jr $ra)
    python -X utf8 tools/debug/lst.py x TARGET [TARGET ...]   jal / lui-pair / pointer-word references, one pass
"""
import re
import struct
import sys
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs

ROOT = Path(__file__).resolve().parents[2]
EXE = (ROOT / "work/disc/SLPS_015.49").read_bytes()
BASE = 0x8001F800
MD = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
MD.skipdata = True
END = BASE + len(EXE)
CODE = BASE + 0x800 + 0x3000  # .rdata sits before the code
MEM = re.compile(r"(\w+), (-?\w*)\((\w+)\)")
KEEP = ("sw", "sh", "sb", "swl", "swr", "b", "j", "mult", "nop")  # mnemonics that write no register


def walk(start: int, end: int):
    """Yield (addr, text, resolved address or None), tracking lui per register linearly."""
    hi: dict[str, int] = {}
    for a, _, m, o in MD.disasm_lite(EXE[start - BASE:end - BASE], start):
        o = o.replace("$", "")
        res = None
        if m == "lui":
            r, v = o.split(", ")
            hi[r] = int(v, 0) << 16
            continue
        mem = MEM.fullmatch(o)
        if mem and mem[3] in hi:
            res = (hi[mem[3]] + int(mem[2] or "0", 0)) & 0xFFFFFFFF
            o = f"{mem[1]}, [{res:08x}]"
        elif m in ("addiu", "ori"):
            d, s, v = o.split(", ")
            if s in hi:
                res = (hi[s] + int(v, 0)) & 0xFFFFFFFF
                o = f"{d}, ={res:08x}"
        yield a, f"{m} {o}", res
        dst = o.split(",")[0]
        if not m.startswith(KEEP):
            hi.pop(dst, None)


def main() -> None:
    if sys.argv[1] == "x":
        want = {int(t, 16) for t in sys.argv[2:]}
        jal = {0x0C000000 | (t >> 2 & 0x3FFFFFF): t for t in want}
        hits = []
        for i, w in enumerate(struct.unpack_from(f"<{(len(EXE) - 0x800) // 4}I", EXE, 0x800)):
            if w in jal:
                hits.append((jal[w], BASE + 0x800 + 4 * i, "jal"))
            elif w in want:
                hits.append((w, BASE + 0x800 + 4 * i, "word"))
        hits += [(res, a, txt) for a, txt, res in walk(CODE, END) if res in want]
        for t, a, txt in sorted(hits):
            print(f"{t:08x} <- {a:08x} {txt}")
        return
    s = int(sys.argv[1], 16)
    if len(sys.argv) > 2:
        e = s + 4 * int(sys.argv[2][1:]) if sys.argv[2][0] == "+" else int(sys.argv[2], 16)
    else:
        e = EXE.index(b"\x08\x00\xe0\x03", s - BASE) + BASE + 8
    for a, txt, _ in walk(s, e):
        if not txt.startswith("nop"):
            print(f"{a & 0xFFFFF:05x} {txt.replace(' 0x800', ' @')}")


if __name__ == "__main__":
    main()
