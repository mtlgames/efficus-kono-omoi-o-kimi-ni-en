"""Generate tbl/jp.tbl from Efficus's custom font table (FILES.FAD[0] entry 1) plus observed extras."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import fad

# Verified special Shift-JIS codes in docs/re/text.md
SPECIAL_CTRL = {
    0x81A7: "{nl}",     # 〒 = newline
    0x8197: "{first}",  # ＠ = player first name (RAM 0x800B5538)
    0x818F: "{last}",   # ￥ = player last name (RAM 0x800AC538)
    0x8184: "{full}",   # ＞ = player full name / nickname (RAM 0x800AC510)
    0x8740: "{sigh}",   # ① = custom sigh puff icon
    0x8741: "{sweat}",  # ② = custom sweat drop icon
    0x8742: "{heart}",  # ③ = custom heart icon
}

# Shift-JIS codes used in text/credits/UI that are absent from FILES.FAD[0] entry 1
EXTRA_SJIS = [
    0x814F,  # ＾ (digit placeholder in FILES[18])
    0x8150,  # ￣ (branch mark in FILES[18])
    0x8151,  # ＿ (blank spacer in EXE menus / FILES[12]e7)
    0x8159,  # 〆 (credits marker in FILES[37]e2)
    0x8162,  # ｜ (branch mark in FILES[18])
    0x8182,  # ≠ (credits marker in FILES[37]e2)
    0x8191,  # ￠ (credits marker in FILES[37]e2)
    0x8192,  # ￡ (credits marker in FILES[37]e2)
]


def generate(disc_dir: Path = ROOT / "work" / "disc", out_path: Path = ROOT / "tbl" / "jp.tbl") -> Path:
    exe = (disc_dir / "SLPS_015.49").read_bytes()
    files_tbl = fad.read_table(exe, "FILES.FAD")
    files_recs = fad.unpack_archive((disc_dir / "FILES.FAD").read_bytes(), files_tbl, allow_raw=True)
    f0_tbl_bytes = files_recs[0].entries[1].data
    assert f0_tbl_bytes is not None
    font_le = struct.unpack_from(f"<{len(f0_tbl_bytes) // 2}H", f0_tbl_bytes)

    seen_codes: set[int] = set()
    lines: list[str] = [
        "# Efficus: Kono Omoi o Kimi ni... (PS1, SLPS_015.49) Japanese Shift-JIS table",
        "# Generated from FILES.FAD[0] entry 1 (custom 16x16 font table) + observed non-font symbols.",
        "# Control tokens: {end}, {nl}, {first}, {last}, {full}, {sigh}, {sweat}, {heart}",
        "",
        "00={end}",
        "",
        "# Printable ASCII (used in EXE printf strings, 'km' in SCENA, and FILES[19]e45)",
    ]

    for b in range(0x20, 0x7F):
        val = r"\s" if b == 0x20 else chr(b)
        lines.append(f"{b:02X}={val}")

    lines.extend(["", "# Special game control codes / custom icons"])
    for code, token in SPECIAL_CTRL.items():
        lines.append(f"{code:04X}={token}")
        seen_codes.add(code)

    lines.extend(["", "# Extra Shift-JIS symbols used in EXE/FILES but absent from font table"])
    for code in EXTRA_SJIS:
        ch = struct.pack(">H", code).decode("cp932")
        lines.append(f"{code:04X}={ch}")
        seen_codes.add(code)

    lines.extend(["", "# Font table glyphs (FILES.FAD[0] entry 1, unique Shift-JIS codes)"])
    for le in font_le:
        if le == 0xFFFF:
            continue
        code = ((le & 0xFF) << 8) | (le >> 8)
        if code in seen_codes:
            continue
        seen_codes.add(code)
        ch = struct.pack(">H", code).decode("cp932")
        lines.append(f"{code:04X}={ch}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return out_path


if __name__ == "__main__":
    p = generate()
    print(f"wrote {p}")
