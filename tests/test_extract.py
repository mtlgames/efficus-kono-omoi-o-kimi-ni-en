"""Phase 4 extraction tests: table codec, byte-exact roundtrip, and full range coverage."""
from __future__ import annotations

import collections
import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import fad
from tbl import Table

DISC = ROOT / "work" / "disc"
SCRIPT = ROOT / "script"
TBL = ROOT / "tbl" / "jp.tbl"


def _require_disc() -> None:
    for name in ("SLPS_015.49", "SCENA.FAD", "FILES.FAD"):
        if not (DISC / name).is_file():
            pytest.skip(f"missing {DISC / name}; run tools/build.py --work work first")


@pytest.fixture(scope="module")
def table() -> Table:
    return Table.load(TBL)


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads((SCRIPT / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def disc_data() -> tuple[bytes, list[fad.FadRecord], list[fad.FadRecord]]:
    _require_disc()
    exe = (DISC / "SLPS_015.49").read_bytes()
    scena = fad.unpack_archive((DISC / "SCENA.FAD").read_bytes(), fad.read_table(exe, "SCENA.FAD"))
    files = fad.unpack_archive((DISC / "FILES.FAD").read_bytes(), fad.read_table(exe, "FILES.FAD"), allow_raw=True)
    return exe, scena, files


def test_table_no_duplicate_values_and_special_tokens(table: Table) -> None:
    by_val: dict[str, list[bytes]] = collections.defaultdict(list)
    for code, val in table.dec.items():
        by_val[val].append(code)
    dups = {val: [c.hex().upper() for c in codes] for val, codes in by_val.items() if len(codes) > 1}
    assert not dups, f"duplicate table values: {dups}"

    # Verify Efficus control tokens & custom icons roundtrip byte-exact
    sample = bytes.fromhex("819781A7818F818487408741874200")
    decoded, used = table.decode(sample)
    assert used == len(sample)
    assert decoded == "{first}{nl}{last}{full}{sigh}{sweat}{heart}{end}"
    assert table.encode(decoded) == sample

    # Verify ASCII and fullwidth space roundtrip
    ascii_sample = b"20km %s test\x00"
    dec_a, used_a = table.decode(ascii_sample)
    assert used_a == len(ascii_sample)
    assert table.encode(dec_a) == ascii_sample


def test_source_hashes_match_manifest(manifest: dict, disc_data: tuple[bytes, list[fad.FadRecord], list[fad.FadRecord]]) -> None:
    import hashlib

    for name, meta in manifest["sources"].items():
        raw = (DISC / name).read_bytes()
        assert len(raw) == meta["size"], f"{name}: size mismatch"
        assert hashlib.sha1(raw).hexdigest() == meta["sha1"], f"{name}: sha1 mismatch"


def test_script_roundtrip_and_coverage(
    table: Table,
    manifest: dict,
    disc_data: tuple[bytes, list[fad.FadRecord], list[fad.FadRecord]],
) -> None:
    _exe, scena, files = disc_data
    script_metas = manifest["scena_scripts"] + manifest["files_scripts"]
    assert len(script_metas) == 44

    # Verify non-text SCENA records have zero dialogue opcodes
    assert manifest["non_text_scena"] == [29]
    s29 = scena[29].entries[0].data
    for pos in range(0, len(s29) - 3, 4):
        w = struct.unpack_from("<I", s29, pos)[0]
        if (w >> 24) in (0x42, 0x43, 0x47):
            p = w & 0xFFFFFF
            assert not (pos < p < len(s29) and s29[p:p + 1] in (b"\x81", b"\x82", b"\x83"))

    total_strings = 0
    for meta in script_metas:
        if meta["archive"] == "SCENA.FAD":
            blob = scena[meta["record"]].entries[meta["entry"]].data
        else:
            blob = files[meta["record"]].entries[meta["entry"]].data
        assert len(blob) == meta["size"]

        entries = json.loads((SCRIPT / meta["file"]).read_text(encoding="utf-8"))
        assert len(entries) == meta["strings"]
        by_off = {e["offset"]: e for e in entries}
        assert len(by_off) == len(entries)

        # Roundtrip every string and confirm NUL termination
        covered = bytearray(len(blob))
        for e in entries:
            off, length = e["offset"], e["len"]
            raw = blob[off : off + length]
            assert blob[off + length] == 0, f"{e['id']}: missing NUL terminator"
            assert table.encode(e["jp"]) == raw, f"{e['id']}: roundtrip mismatch"
            assert table.decode(raw, length=len(raw))[0] == e["jp"], f"{e['id']}: decode mismatch"
            for k in range(off, off + length + 1):
                assert not covered[k], f"{e['id']}: overlap at {k:#x}"
                covered[k] = 1
            total_strings += 1

        # Confirm every 0x42/0x43/0x47 in bytecode points to an extracted entry start
        code_end = meta["code_end"]
        ref_counts: dict[int, int] = collections.Counter()
        for cp in range(0, code_end, 4):
            w = struct.unpack_from("<I", blob, cp)[0]
            op, val = w >> 24, w & 0xFFFFFF
            if op in (0x42, 0x43, 0x47):
                assert val in by_off, f"{meta['file']} @{cp:#x}: unextracted ptr {val:#x}"
                assert cp in by_off[val]["refs"], f"{meta['file']} @{cp:#x}: missing ref for {val:#x}"
                ref_counts[val] += 1
        for off, e in by_off.items():
            assert len(e["refs"]) == ref_counts[off], f"{e['id']}: ref count mismatch"

        # Confirm zero uncovered non-zero bytes in string pool
        pool_end = meta["tail_start"] if meta["has_tail_37"] else meta["str_end"]
        for k in range(code_end, pool_end):
            assert covered[k] or blob[k] == 0, f"{meta['file']}: uncovered byte {blob[k]:#x} at {k:#x}"

    assert total_strings == 30883


def test_files_tables_roundtrip_and_coverage(
    table: Table,
    manifest: dict,
    disc_data: tuple[bytes, list[fad.FadRecord], list[fad.FadRecord]],
) -> None:
    _exe, _scena, files = disc_data
    for fname, meta in manifest["files_tables"].items():
        rec = files[meta["record"]]
        blob = rec.raw if meta["entry"] is None else rec.entries[meta["entry"]].data
        assert len(blob) == meta["size"]
        entries = json.loads((SCRIPT / fname).read_text(encoding="utf-8"))

        if fname == "files_19.json":
            # Name-entry grid: every non-zero byte except trailing 0x1A EOF byte must be covered
            covered = bytearray(len(blob))
            for e in entries:
                off, length = e["offset"], e["len"]
                raw = blob[off : off + length]
                assert table.encode(e["jp"]) == raw, f"{e['id']}: roundtrip mismatch"
                assert blob[off + length] == 0, f"{e['id']}: missing NUL"
                for k in range(off, off + length + 1):
                    covered[k] = 1
            eof = meta["eof_byte_at"]
            assert blob[eof] == 0x1A
            for k in range(eof):
                assert covered[k] or blob[k] == 0, f"{fname}: uncovered byte {blob[k]:#x} at {k:#x}"
            continue

        start = meta["start"]
        count = meta["count"]
        stride = meta["stride"]
        field_len = meta["field_len"]
        by_idx = {e["index"]: e for e in entries}

        for i in range(count):
            off = start + i * stride
            slot = blob[off : off + field_len]
            z = slot.find(b"\x00")
            assert z != -1 and not any(slot[z:])
            raw = slot[:z]
            if i in by_idx:
                e = by_idx[i]
                assert e["offset"] == off
                assert e["len"] == len(raw)
                assert table.encode(e["jp"]) == raw, f"{e['id']}: roundtrip mismatch"
            else:
                # Only FILES[26] skips empty slots
                assert fname == "files_26.json" and not raw, f"{fname}[{i}]: non-empty slot skipped"

        if "trailing_zero_bytes" in meta:
            tail = blob[start + count * stride :]
            assert len(tail) == meta["trailing_zero_bytes"] and not any(tail)


def test_exe_roundtrip_and_coverage(
    table: Table,
    manifest: dict,
    disc_data: tuple[bytes, list[fad.FadRecord], list[fad.FadRecord]],
) -> None:
    exe, _scena, files = disc_data
    entries = json.loads((SCRIPT / "slps_015_49.json").read_text(encoding="utf-8"))
    assert len(entries) == manifest["exe_count"]

    covered = bytearray(len(exe))
    for e in entries:
        off, length = e["offset"], e["len"]
        raw = exe[off : off + length]
        assert exe[off + length] == 0, f"{e['id']}: missing NUL"
        assert table.encode(e["jp"]) == raw, f"{e['id']}: roundtrip mismatch"
        assert "BISLPS-" not in e["jp"], f"{e['id']}: save ID leaked into script"
        for k in range(off, off + length + 1):
            assert not covered[k], f"{e['id']}: overlap at {k:#x}"
            covered[k] = 1

    # Verify zero uncovered Shift-JIS kana/kanji strings (>=2 chars) remain in EXE data sections
    f0_tbl_bytes = files[0].entries[1].data
    font_le = struct.unpack_from(f"<{len(f0_tbl_bytes) // 2}H", f0_tbl_bytes)
    font_be_set = {((c & 0xFF) << 8) | (c >> 8) for c in font_le if c != 0xFFFF}

    for start_reg, end_reg in ((0x00800, 0x08000), (0x79000, len(exe))):
        i = start_reg
        while i < end_reg:
            if covered[i]:
                i += 1
                continue
            s = i
            chars = 0
            kk = 0
            while i + 1 < end_reg and not covered[i]:
                c = (exe[i] << 8) | exe[i + 1]
                if c in font_be_set:
                    if 0x829F <= c <= 0x82F1 or 0x8340 <= c <= 0x8396 or 0x889F <= c <= 0x9FFC:
                        kk += 1
                    chars += 1
                    i += 2
                else:
                    break
            if chars >= 2 and kk >= 1 and i < end_reg and exe[i] == 0 and (s == 0 or exe[s - 1] == 0 or s % 4 == 0):
                txt = exe[s:i].decode("cp932", "replace")
                pytest.fail(f"uncovered Shift-JIS string in SLPS_015.49 at {s:#07x}: {txt!r}")
            i = s + 1
