"""Identity tests: clean unpack -> repack reproduces the original disc and .FAD archives byte-for-byte."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build as disc_build
import check_rom
import fad


@pytest.fixture(scope="module")
def unpacked_disc(tmp_path_factory: pytest.TempPathFactory) -> tuple[str, Path, Path]:
    if not list((ROOT / "rom").glob("*.bin")):
        pytest.skip("no dump in rom/")
    check_rom.check()
    expected_sha1, _bin_path, cue_path = disc_build.load_rom_spec()
    work = tmp_path_factory.mktemp("disc")
    xml_path = disc_build.unpack_disc(cue_path, work)
    return expected_sha1, work / "disc", xml_path


def test_disc_identity_repack(unpacked_disc: tuple[str, Path, Path], tmp_path: Path) -> None:
    expected_sha1, _tree, xml_path = unpacked_disc
    out_bin = tmp_path / "efficus_en.bin"
    out_cue = tmp_path / "efficus_en.cue"
    disc_build.pack_disc(xml_path, out_bin, out_cue)
    assert disc_build.sha1_file(out_bin) == expected_sha1
    cue_text = out_cue.read_text(encoding="utf-8")
    assert 'FILE "efficus_en.bin" BINARY' in cue_text
    assert "TRACK 01 MODE2/2352" in cue_text


@pytest.mark.parametrize("archive", fad.STANDARD_ARCHIVES)
def test_fad_identity_roundtrip(unpacked_disc: tuple[str, Path, Path], archive: str) -> None:
    _sha1, tree, _xml = unpacked_disc
    exe_orig = (tree / "SLPS_015.49").read_bytes()
    orig_data = (tree / archive).read_bytes()
    orig_table = fad.read_table(exe_orig, archive)

    allow_raw = archive == "FILES.FAD"
    records = fad.unpack_archive(orig_data, orig_table, allow_raw=allow_raw)
    repacked_data, new_table = fad.pack_archive(records)

    assert new_table == orig_table
    assert repacked_data == orig_data

    exe_copy = bytearray(exe_orig)
    fad.write_table(exe_copy, archive, new_table)
    assert bytes(exe_copy) == exe_orig


def test_files_fad_raw_record_boundaries(unpacked_disc: tuple[str, Path, Path]) -> None:
    _sha1, tree, _xml = unpacked_disc
    exe_orig = (tree / "SLPS_015.49").read_bytes()
    files_data = (tree / "FILES.FAD").read_bytes()
    table = fad.read_table(exe_orig, "FILES.FAD")
    records = fad.unpack_archive(files_data, table, allow_raw=True)
    raw_indices = [i for i, rec in enumerate(records) if rec.is_raw]
    assert raw_indices == [*range(13, 19), *range(27, 37)]
