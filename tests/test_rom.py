"""The dump in rom/ is the one rom.sha1 names (skips when there is no dump, e.g. a fresh clone)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom


def test_dump_matches():
    if not list((ROOT / "rom").glob("*.bin")):
        pytest.skip("no dump in rom/")
    check_rom.check()


def test_wrong_dump_is_refused(tmp_path):
    bad = tmp_path / "rom.sha1"
    bad.write_text("0" * 40 + "  rom.sha1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        check_rom.check(bad)
