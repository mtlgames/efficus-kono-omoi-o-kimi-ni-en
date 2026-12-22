"""The dump, unpacked fresh for each test run: tests never read work/, which can be stale or missing."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build as disc_build
import check_rom


@pytest.fixture(scope="session")
def unpacked_disc(tmp_path_factory: pytest.TempPathFactory) -> tuple[str, Path, Path]:
    """(SHA-1 of the dump, folder of its files, mkpsxiso XML)"""
    if not list((ROOT / "rom").glob("*.bin")):
        pytest.skip("no dump in rom/")
    check_rom.check()
    expected_sha1, _bin_path, cue_path = disc_build.load_rom_spec()
    work = tmp_path_factory.mktemp("disc")
    xml_path = disc_build.unpack_disc(cue_path, work)
    return expected_sha1, work / "disc", xml_path
