"""List script words with their opcodes: python -X utf8 tools/debug/show_code.py scena_30 1034 [COUNT]   (hex offset)"""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import tour

stem, at, count = sys.argv[1], int(sys.argv[2], 16), int((sys.argv[3:] or ["24"])[0])
blob = tour.scripts()[stem][1]
text = {r: e["jp"] for e in tour.insert.load_script()[stem] for r in e["refs"]}
for o in range(at, at + 4 * count, 4):
    w = struct.unpack_from("<I", blob, o)[0]
    print(f"{o:05X}  {w >> 24:02X} {w & 0xFFFFFF:06X}  {text.get(o, '')}")
