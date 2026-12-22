"""Extract all uncompressed Shift-JIS text from Efficus (PS1) into script/*.json.

Sources:
  - SCENA.FAD: 41 bytecode scripts ([0..28], [30..41]; [29] is non-text animation/camera bytecode)
  - FILES.FAD:
      [12] e7  janitor fixed-width strings (92 x 38 B)
      [19] e45 name-entry character grid (0x364 B, null-separated rows)
      [20] e2  bytecode script (prologue)
      [21] e2  bytecode script (part-time job)
      [22] e2  bytecode script (end of term)
      [23] e0  date location names (24 x 48 B records, 32 B name field)
      [26] e0  omake / gallery labels (654 x 22 B, 456 non-empty)
      [37] e2  credits (103 x 38 B, +2 trailing zero bytes)
      [40] e0  date spot menu (43 x 32 B starting at 0x180)
      [41] e0  memory card messages (41 x 38 B, +6 trailing zero bytes)
  - SLPS_015.49: .rdata, .data, and .sdata text regions (excluding ASCII save IDs/debug printf)

Never overwrites existing JSON files unless --force is passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import fad
from tbl import Table

OP_NAMES = {
    0x42: "speaker",
    0x43: "dialogue",
    0x47: "choice",
}

# Explicit, verified SLPS_015.49 text ranges: (start, end, group, fixed_stride_or_None, default_status)
EXE_RANGES: list[tuple[int, int, str, int | None, str]] = [
    (0x01224, 0x01307, "exe_talk", None, "todo"),
    (0x01904, 0x01919, "title_menu", None, "todo"),
    (0x01980, 0x01990,"map_area", None, "todo"),
    (0x01990, 0x019AA, "save_title", None, "todo"),
    (0x019D0, 0x019DF, "yes_no", None, "todo"),
    (0x019E0, 0x01A2F, "exe_name_short", 8, "todo"),
    (0x01A30, 0x01AE0, "exe_phone", 16, "data"),
    (0x01AE0, 0x01B57, "exe_name_call", 12, "todo"),
    (0x01B58, 0x01B67, "profile_date", None, "data"),  # '４', '１１', '？'
    (0x01B6C, 0x01BCE, "profile_label", None, "todo"),
    (0x01BD0, 0x01C5A, "exe_name_full", None, "todo"),
    (0x01C5C, 0x01C6F, "profile_date", None, "todo"),
    (0x01C94, 0x01D24, "exe_talk", None, "todo"),
    (0x01D24, 0x01D3C, "room_menu", None, "todo"),
    (0x01D3C, 0x01D51, "exe_talk", None, "todo"),
    (0x01DF4, 0x01E34, "save_slot", None, "todo"),
    (0x01E34, 0x01E50, "save_title", None, "todo"),
    (0x01E50, 0x01FB7, "exe_talk", None, "todo"),
    (0x01FD4, 0x0200C, "exe_talk", None, "todo"),
    (0x0200C, 0x02038, "calendar_plan", None, "todo"),
    (0x02038, 0x0204F, "name_prompt", None, "todo"),
    (0x02070, 0x0210F, "exe_name_wide", 16, "todo"),
    (0x02110, 0x02125, "pause_menu", None, "todo"),
    (0x811D0, 0x81204, "exe_talk", None, "todo"),
    (0x81204, 0x81224, "choice", None, "todo"),
    (0x81224, 0x81254, "exe_talk", None, "todo"),
    (0x81254, 0x8126C, "choice", None, "todo"),
    (0x8126C, 0x81289, "exe_talk", None, "todo"),
    (0x81380, 0x8166D, "exe_talk", 0x32, "todo"),
    (0x816C8, 0x81711, "exe_talk", None, "todo"),
    (0x81758, 0x81761, "exe_talk", None, "todo"),
    (0x817B0, 0x8181D, "exe_talk", None, "todo"),
    (0x86948, 0x86970, "exe_default_name", None, "todo"),
    (0x869A0, 0x86A4B, "exe_name_grid", 20, "data"),  # insert.NAME_HINT replaces it
    (0x8C388, 0x8C390,"title_menu", None, "todo"),  # おまけ
    (0x8C390, 0x8C39F, "map_area", None, "todo"),  # 郊外, 住宅地
    (0x8C3A8, 0x8C3B0, "profile_size", None, "data"),  # Ｔ, ？？
    (0x8C3B4, 0x8C3BE, "profile_size", None, "data"),  # Ｂ, Ｗ, Ｈ
    (0x8C3C8, 0x8C3DA, "profile_size", None, "data"),  # １..５
    (0x8C3E8, 0x8C3ED, "room_menu", None, "todo"),  # 寝る
]

# Non-translatable single-token strings in credits / speaker / spacer cells
CREDITS_DATA_TOKENS = {"￡", "≠", "￠", "〆"}
PHONE_DATA_TOKENS = {"｜", "￣", "￠", "￡", "　"}  # end-of-branch marks the phone code compares, never drawn
NON_JP_TOKENS = {"{first}", "{last}", "{full}", "{nl}", "＿", "　", " "}


def _write_json(path: Path, obj: object, *, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return True


def _sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def joined_lines(data: bytes, code_end: int, entries: list[dict]) -> list[list[str]]:
    """On-screen lines built from several strings: string ids in drawing order, "<name>" for an 0x52 call.

    The call draws what the speaker calls the player ({first}くん, 先輩..). A line ends at {nl} or at any other opcode.
    """
    at = {r: e for e in entries for r in e["refs"] if data[r + 3] == 0x43}
    lines, cur = [], []
    for o in range(0, code_end, 4):
        if o in at:
            cur.append(at[o]["id"])
        elif data[o + 3] == 0x52 and struct.unpack_from("<I", data, o)[0] & 0xFFFFFF < code_end:
            cur.append("<name>")
        else:
            lines.append(cur)
            cur = []
        if o in at and at[o]["jp"].endswith("{nl}"):
            lines.append(cur)
            cur = []
    return [ln for ln in lines if len(ln) > 1 and ln != ["<name>"] * len(ln)]


def parse_script_blob(data: bytes, stem: str, table: Table) -> tuple[dict | None, list[dict]]:
    """Parse one SCENA.FAD or FILES[20..22].e2 bytecode script blob.

    Returns (metadata, entries). Returns (None, []) for pure non-text scripts (e.g. SCENA[29]).
    """
    code_end = len(data)
    pos = 0
    raw_refs: list[tuple[int, int, int]] = []  # (code_off, opcode, target_off)
    while pos + 4 <= code_end:
        w = struct.unpack_from("<I", data, pos)[0]
        op = w >> 24
        val = w & 0xFFFFFF
        if op in OP_NAMES:
            if not (pos < val < len(data)):
                raise ValueError(f"{stem}: invalid text ptr @{pos:#x}: {w:#010x}")
            raw_refs.append((pos, op, val))
            if val < code_end:
                code_end = val
        pos += 4

    if not raw_refs:
        return None, []

    # Scan [0, code_end) for 0x37 tail pointers and 0x3C/0x52 bytecode branch pointers
    tail_start = len(data)
    has_tail_37 = False
    for cp in range(0, code_end, 4):
        w = struct.unpack_from("<I", data, cp)[0]
        op = w >> 24
        val = w & 0xFFFFFF
        if op == 0x37:
            if not (code_end <= val < len(data)):
                raise ValueError(f"{stem}: invalid 0x37 tail ptr @{cp:#x}: {w:#010x}")
            has_tail_37 = True
            if val < tail_start:
                tail_start = val
        elif op in (0x3C, 0x52):
            if val >= code_end or val % 4 != 0:
                raise ValueError(f"{stem}: invalid 0x{op:02X} ctrl ptr @{cp:#x}: {w:#010x}")

    # Collect refs and last speaker context per unique string offset
    by_off: dict[int, dict] = {}
    cur_speaker = ""
    # Walk linear bytecode order to record a helpful speaker hint for dialogue lines
    code_op_by_off = {cp: (op, val) for cp, op, val in raw_refs}
    for cp in sorted(code_op_by_off):
        op, val = code_op_by_off[cp]
        end = data.find(b"\x00", val)
        if end == -1:
            raise ValueError(f"{stem}: unterminated string @{val:#x}")
        raw = data[val:end]
        jp, _ = table.decode(raw, length=len(raw))
        if op == 0x42:
            cur_speaker = jp
        info = by_off.setdefault(val, {"ops": set(), "refs": [], "speaker": "", "raw": raw, "jp": jp})
        info["ops"].add(op)
        info["refs"].append(cp)
        if op == 0x43 and not info["speaker"]:
            info["speaker"] = cur_speaker

    entries: list[dict] = []
    max_str_end = code_end
    cursor = code_end
    for off in sorted(by_off):
        if off < cursor:
            raise ValueError(f"{stem}: overlapping string @{off:#x} < {cursor:#x}")
        if off > cursor and any(data[cursor:off]):
            raise ValueError(f"{stem}: non-zero gap {cursor:#x}..{off:#x} in string pool")
        info = by_off[off]
        raw = info["raw"]
        jp = info["jp"]
        ops = sorted(info["ops"])
        if 0x47 in ops:
            group = "choice"
        elif ops == [0x42]:
            group = "speaker"
        else:
            group = "dialogue"

        status = "data" if jp in NON_JP_TOKENS else "todo"
        entry: dict = {
            "id": f"{stem}:{off:04X}",
            "offset": off,
            "len": len(raw),
            "group": group,
            "op": [f"0x{o:02X}" for o in ops],
            "refs": info["refs"],
        }
        if group == "dialogue" and info["speaker"]:
            entry["speaker"] = info["speaker"]
        entry.update({
            "jp": jp,
            "en": "",
            "max": None,
            "status": status,
            "notes": "",
        })
        entries.append(entry)
        cursor = off + len(raw) + 1
        max_str_end = cursor

    if has_tail_37:
        if max_str_end > tail_start:
            raise ValueError(f"{stem}: string pool end {max_str_end:#x} > tail_start {tail_start:#x}")
        if any(data[max_str_end:tail_start]):
            raise ValueError(f"{stem}: non-zero gap {max_str_end:#x}..{tail_start:#x} before tail")

    meta = {
        "file": f"{stem}.json",
        "size": len(data),
        "code_end": code_end,
        "str_end": max_str_end,
        "tail_start": tail_start if has_tail_37 else None,
        "has_tail_37": has_tail_37,
        "trailing_bytes": len(data) - max_str_end,
        "refs": len(raw_refs),
        "strings": len(entries),
    }
    return meta, entries


def extract_fixed_table(
    data: bytes,
    stem: str,
    table: Table,
    *,
    start: int,
    count: int,
    stride: int,
    field_len: int,
    group: str,
    skip_empty: bool = False,
    data_tokens: set[str] = frozenset(),
) -> list[dict]:
    entries: list[dict] = []
    for i in range(count):
        off = start + i * stride
        slot = data[off : off + field_len]
        z = slot.find(b"\x00")
        if z == -1:
            raise ValueError(f"{stem}[{i}] @{off:#x}: missing NUL terminator in {field_len}-byte slot")
        if any(slot[z:]):
            raise ValueError(f"{stem}[{i}] @{off:#x}: non-zero byte after NUL in fixed slot")
        raw = slot[:z]
        if skip_empty and not raw:
            continue
        jp, _ = table.decode(raw, length=len(raw))
        status = "data" if (not raw or jp in data_tokens or jp in NON_JP_TOKENS) else "todo"
        entries.append({
            "id": f"{stem}:{off:04X}",
            "index": i,
            "offset": off,
            "len": len(raw),
            "slot_len": field_len,
            "group": group,
            "jp": jp,
            "en": "",
            "max": field_len - 1,
            "status": status,
            "notes": "",
        })
    return entries


def extract_name_grid(data: bytes, stem: str, table: Table) -> list[dict]:
    """Extract FILES[19].e45 null-separated name-entry grid (trailing 0x1A EOF byte excluded)."""
    entries: list[dict] = []
    end_limit = len(data) - 1 if data.endswith(b"\x1a") else len(data)
    p = 0
    idx = 0
    while p < end_limit:
        if data[p] == 0:
            p += 1
            continue
        z = data.find(b"\x00", p, end_limit)
        if z == -1:
            z = end_limit
        raw = data[p:z]
        jp, _ = table.decode(raw, length=len(raw))
        entries.append({
            "id": f"{stem}:{p:04X}",
            "index": idx,
            "offset": p,
            "len": len(raw),
            "slot_len": len(raw) + 1,
            "group": "name_grid",
            "jp": jp,
            "en": "",
            "max": len(raw),
            "status": "data",  # insert.name_grid replaces the whole page
            "notes": "",
        })
        p = z + 1
        idx += 1
    return entries


def extract_exe(exe: bytes, table: Table, ram_base: int = 0x8001F800) -> list[dict]:
    entries: list[dict] = []
    for start, end, group, stride, default_status in EXE_RANGES:
        if stride is not None:
            pos = start
            while pos < end:
                slot_end = min(pos + stride, end)
                z = exe.find(b"\x00", pos, slot_end)
                if z == -1:
                    raise ValueError(f"SLPS @{pos:#x}: unterminated fixed slot (stride {stride})")
                raw = exe[pos:z]
                jp, _ = table.decode(raw, length=len(raw))
                status = "data" if (default_status == "data" or jp in NON_JP_TOKENS) else "todo"
                entries.append({
                    "id": f"slps:{pos:05X}",
                    "offset": pos,
                    "ram": f"0x{ram_base + pos:08X}",
                    "len": len(raw),
                    "slot_len": stride,
                    "group": group,
                    "jp": jp,
                    "en": "",
                    "max": stride - 1,
                    "status": status,
                    "notes": "",
                })
                pos += stride
        else:
            pos = start
            while pos < end:
                if exe[pos] == 0:
                    pos += 1
                    continue
                z = exe.find(b"\x00", pos, end + 1)
                if z == -1 or z > end:
                    raise ValueError(f"SLPS @{pos:#x}: unterminated string in range {start:#x}..{end:#x}")
                raw = exe[pos:z]
                # Measure trailing NUL bytes up to next non-zero byte (or range end) for slot_len info
                nxt = z + 1
                while nxt < end and exe[nxt] == 0:
                    nxt += 1
                jp, _ = table.decode(raw, length=len(raw))
                status = "data" if (default_status == "data" or jp in NON_JP_TOKENS) else "todo"
                entries.append({
                    "id": f"slps:{pos:05X}",
                    "offset": pos,
                    "ram": f"0x{ram_base + pos:08X}",
                    "len": len(raw),
                    "slot_len": nxt - pos,
                    "group": group,
                    "jp": jp,
                    "en": "",
                    "max": None,
                    "status": status,
                    "notes": "",
                })
                pos = z + 1
    return entries


def extract_all(disc_dir: Path, out_dir: Path, tbl_path: Path, *, force: bool = False) -> dict:
    table = Table.load(tbl_path)
    exe = (disc_dir / "SLPS_015.49").read_bytes()
    scena_bytes = (disc_dir / "SCENA.FAD").read_bytes()
    files_bytes = (disc_dir / "FILES.FAD").read_bytes()

    scena_recs = fad.unpack_archive(scena_bytes, fad.read_table(exe, "SCENA.FAD"))
    files_recs = fad.unpack_archive(files_bytes, fad.read_table(exe, "FILES.FAD"), allow_raw=True)

    written = 0
    skipped = 0
    total_entries = 0
    scena_meta: list[dict] = []
    files_scripts_meta: list[dict] = []

    def emit(name: str, obj: object, count: int) -> None:
        nonlocal written, skipped, total_entries
        total_entries += count
        if _write_json(out_dir / name, obj, force=force):
            written += 1
        else:
            skipped += 1

    # 1. SCENA.FAD scripts
    non_text_scena: list[int] = []
    joined: list[list[str]] = []
    for i, rec in enumerate(scena_recs):
        assert rec.entries is not None and len(rec.entries) == 1
        stem = f"scena_{i:02d}"
        meta, entries = parse_script_blob(rec.entries[0].data, stem, table)
        if meta is None:
            non_text_scena.append(i)
            continue
        meta["archive"] = "SCENA.FAD"
        meta["record"] = i
        meta["entry"] = 0
        scena_meta.append(meta)
        joined.extend(joined_lines(rec.entries[0].data, meta["code_end"], entries))
        emit(f"{stem}.json", entries, len(entries))

    # 2. FILES.FAD bytecode scripts ([20], [21], [22] entry 2)
    for fi in (20, 21, 22):
        rec = files_recs[fi]
        assert rec.entries is not None
        stem = f"files_{fi:02d}"
        meta, entries = parse_script_blob(rec.entries[2].data, stem, table)
        assert meta is not None
        meta["archive"] = "FILES.FAD"
        meta["record"] = fi
        meta["entry"] = 2
        files_scripts_meta.append(meta)
        joined.extend(joined_lines(rec.entries[2].data, meta["code_end"], entries))
        emit(f"{stem}.json", entries, len(entries))

    # 3. FILES.FAD fixed tables & name-entry grid
    f12 = extract_fixed_table(
        files_recs[12].entries[7].data, "files_12", table,
        start=0, count=92, stride=38, field_len=38, group="janitor",
    )
    for e in f12:
        if e["offset"] >= 0xBBA:
            e["group"] = "event_name"  # fills the %s of slps:01F4C
        elif e["offset"] >= 0x980:
            e["group"] = "calendar_event"
    emit("files_12.json", f12, len(f12))

    # Raw records (no .FAD header): [17] profile page values, [18] phone calls
    f17 = extract_fixed_table(
        files_recs[17].raw, "files_17", table,
        start=0x51400, count=52, stride=16, field_len=16, group="profile_value",
    )
    emit("files_17.json", f17, len(f17))
    f18 = extract_fixed_table(
        files_recs[18].raw, "files_18", table,
        start=0x11400, count=283, stride=36, field_len=36, group="phone_call", data_tokens=PHONE_DATA_TOKENS,
    )
    for e in f18:
        if "＾" in e["jp"]:  # never drawn: the phone code formats the EXE's %s versions instead (0x800579C8)
            e["status"] = "data"
    emit("files_18.json", f18, len(f18))

    f19 = extract_name_grid(files_recs[19].entries[45].data, "files_19", table)
    emit("files_19.json", f19, len(f19))

    f23 = extract_fixed_table(
        files_recs[23].entries[0].data, "files_23", table,
        start=0, count=24, stride=0x30, field_len=0x20, group="date_location",
    )
    emit("files_23.json", f23, len(f23))

    f26 = extract_fixed_table(
        files_recs[26].entries[0].data, "files_26", table,
        start=0, count=654, stride=22, field_len=22, group="omake_label", skip_empty=True,
    )
    emit("files_26.json", f26, len(f26))

    f37 = extract_fixed_table(
        files_recs[37].entries[2].data, "files_37", table,
        start=0, count=103, stride=38, field_len=38, group="credits", data_tokens=CREDITS_DATA_TOKENS,
    )
    emit("files_37.json", f37, len(f37))

    f40 = extract_fixed_table(
        files_recs[40].entries[0].data, "files_40", table,
        start=0x180, count=43, stride=32, field_len=32, group="map_spot",
    )
    emit("files_40.json", f40, len(f40))

    f41 = extract_fixed_table(
        files_recs[41].entries[0].data, "files_41", table,
        start=0, count=41, stride=38, field_len=38, group="memcard",
    )
    emit("files_41.json", f41, len(f41))

    # 4. SLPS_015.49 strings
    exe_entries = extract_exe(exe, table)
    emit("slps_015_49.json", exe_entries, len(exe_entries))

    manifest = {
        "sources": {
            "SLPS_015.49": {"size": len(exe), "sha1": _sha1(exe)},
            "SCENA.FAD": {"size": len(scena_bytes), "sha1": _sha1(scena_bytes)},
            "FILES.FAD": {"size": len(files_bytes), "sha1": _sha1(files_bytes)},
        },
        "table": "tbl/jp.tbl",
        "non_text_scena": non_text_scena,
        "scena_scripts": scena_meta,
        "files_scripts": files_scripts_meta,
        "joined_lines": joined,
        "files_tables": {
            "files_12.json": {"archive": "FILES.FAD", "record": 12, "entry": 7, "start": 0, "count": 92, "stride": 38, "field_len": 38, "size": len(files_recs[12].entries[7].data)},
            "files_17.json": {"archive": "FILES.FAD", "record": 17, "entry": None, "start": 0x51400, "count": 52, "stride": 16, "field_len": 16, "size": len(files_recs[17].raw)},
            "files_18.json": {"archive": "FILES.FAD", "record": 18, "entry": None, "start": 0x11400, "count": 283, "stride": 36, "field_len": 36, "size": len(files_recs[18].raw)},
            "files_19.json": {"archive": "FILES.FAD", "record": 19, "entry": 45, "size": len(files_recs[19].entries[45].data), "eof_byte_at": 0x363},
            "files_23.json": {"archive": "FILES.FAD", "record": 23, "entry": 0, "start": 0, "count": 24, "stride": 0x30, "field_len": 0x20, "size": len(files_recs[23].entries[0].data), "matrix_start": 0x480},
            "files_26.json": {"archive": "FILES.FAD", "record": 26, "entry": 0, "start": 0, "count": 654, "stride": 22, "field_len": 22, "size": len(files_recs[26].entries[0].data), "non_empty": len(f26)},
            "files_37.json": {"archive": "FILES.FAD", "record": 37, "entry": 2, "start": 0, "count": 103, "stride": 38, "field_len": 38, "size": len(files_recs[37].entries[2].data), "trailing_zero_bytes": 2},
            "files_40.json": {"archive": "FILES.FAD", "record": 40, "entry": 0, "start": 0x180, "count": 43, "stride": 32, "field_len": 32, "size": len(files_recs[40].entries[0].data), "header_table_end": 0x180},
            "files_41.json": {"archive": "FILES.FAD", "record": 41, "entry": 0, "start": 0, "count": 41, "stride": 38, "field_len": 38, "size": len(files_recs[41].entries[0].data), "trailing_zero_bytes": 6},
        },
        "exe_ranges": [
            {"start": s, "end": e, "group": g, "stride": st, "default_status": ds}
            for s, e, g, st, ds in EXE_RANGES
        ],
        "exe_count": len(exe_entries),
        "total_entries": total_entries,
        "written_files": written,
        "skipped_files": skipped,
    }
    _write_json(out_dir / "manifest.json", manifest, force=True)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disc", type=Path, default=ROOT / "work" / "disc", help="Unpacked disc directory")
    parser.add_argument("--cue", type=Path, help="Optional .cue to unpack into a temp dir")
    parser.add_argument("--out", type=Path, default=ROOT / "script", help="Output script directory")
    parser.add_argument("--tbl", type=Path, default=ROOT / "tbl" / "jp.tbl", help="Table file path")
    parser.add_argument("--force", action="store_true", help="Overwrite existing JSON files")
    args = parser.parse_args()

    if args.cue or not (args.disc / "SLPS_015.49").is_file():
        _, _, default_cue = build.load_rom_spec()
        cue = args.cue or default_cue
        with tempfile.TemporaryDirectory(prefix="efficus_extract_") as tmp:
            build.unpack_disc(cue, Path(tmp))
            manifest = extract_all(Path(tmp) / "disc", args.out, args.tbl, force=args.force)
    else:
        manifest = extract_all(args.disc, args.out, args.tbl, force=args.force)

    print(
        f"extracted {manifest['total_entries']} entries across "
        f"{len(manifest['scena_scripts']) + len(manifest['files_scripts']) + len(manifest['files_tables']) + 1} files "
        f"(wrote {manifest['written_files']}, skipped {manifest['skipped_files']})"
    )


if __name__ == "__main__":
    main()
