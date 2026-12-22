"""Build Efficus: Kono Omoi o Kimi ni... (PS1) disc image from the verified original dump."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom
import insert


def _find_iso_tool(name: str) -> Path:
    base = ROOT / "tools" / "mkpsxiso"
    for ext in (".exe", ""):
        hits = sorted(base.rglob(f"{name}{ext}"))
        for hit in hits:
            if hit.is_file():
                return hit
    sys.exit(f"missing {name} under {base}; run fetch_emu.py mkpsxiso")


def load_rom_spec(listing: Path = ROOT / "rom.sha1") -> tuple[str, Path, Path]:
    """Return (expected_sha1, bin_path, cue_path) from rom.sha1."""
    for line in listing.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        sha1, name = line.split(None, 1)
        bin_path = (ROOT / name.strip().lstrip("*")).resolve()
        cue_path = bin_path.with_suffix(".cue")
        return sha1.lower(), bin_path, cue_path
    sys.exit(f"no disc entry found in {listing}")


def sha1_file(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def unpack_disc(cue_path: Path, work_dir: Path) -> Path:
    """Extract cue_path into work_dir/disc and write work_dir/disc.xml with relative paths."""
    dumpsxiso = _find_iso_tool("dumpsxiso")
    work_dir.mkdir(parents=True, exist_ok=True)
    xml_path = work_dir / "disc.xml"
    r = subprocess.run(
        [str(dumpsxiso), "-q", "-x", "disc", "-s", "disc.xml", str(cue_path.resolve())],
        cwd=work_dir,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        sys.exit(f"dumpsxiso failed ({r.returncode}):\n{r.stdout}{r.stderr}")
    return xml_path


def pack_disc(xml_path: Path, out_bin: Path, out_cue: Path) -> None:
    """Repack xml_path into out_bin and out_cue."""
    mkpsxiso = _find_iso_tool("mkpsxiso")
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    out_cue.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        [str(mkpsxiso), "-y", "-q", "-o", str(out_bin.resolve()), "-c", str(out_cue.resolve()), xml_path.name],
        cwd=xml_path.parent,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        sys.exit(f"mkpsxiso failed ({r.returncode}):\n{r.stdout}{r.stderr}")


def build(
    *,
    lang: str = "en",
    out_bin: Path | None = None,
    out_cue: Path | None = None,
    work_dir: Path | None = None,
    verify_identity: bool = False,
    text: dict[str, str] | None = None,
) -> tuple[Path, Path, str]:
    """Verify source dump, unpack cleanly, insert `text` (None: every translated string) unless identity, repack."""
    check_rom.check()
    expected_sha1, _bin_path, cue_path = load_rom_spec()
    if not cue_path.is_file():
        sys.exit(f"missing {cue_path}: copy your .cue file beside the .bin dump")

    target_bin = (out_bin or ROOT / "build" / f"efficus_{lang}.bin").resolve()
    target_cue = (out_cue or target_bin.with_suffix(".cue")).resolve()

    with tempfile.TemporaryDirectory(prefix="efficus_build_") as tmp:
        staging = work_dir or Path(tmp)
        pristine = staging / "pristine"
        if work_dir and pristine.is_dir():  # reused --work folder: only the patched files need restoring
            xml_path = staging / "disc.xml"
        else:
            xml_path = unpack_disc(cue_path, staging)
            pristine.mkdir()
            for name in insert.PATCHED:
                shutil.copy2(staging / "disc" / name, pristine)
        for name in insert.PATCHED:
            shutil.copy2(pristine / name, staging / "disc")
        if not verify_identity:
            overflow = insert.apply(staging / "disc", insert.translated() if text is None else text)
            if overflow:
                print("strings in the overflow area (bytes):", overflow)
            target_bin.parent.mkdir(parents=True, exist_ok=True)
            target_bin.with_suffix(".parts.json").write_text(json.dumps(insert.parts(staging / "disc"), indent=1), encoding="utf-8")
        pack_disc(xml_path, target_bin, target_cue)

    got_sha1 = sha1_file(target_bin)
    if verify_identity and got_sha1 != expected_sha1:
        sys.exit(f"identity build mismatch: got {got_sha1}, expected {expected_sha1}")
    return target_bin, target_cue, got_sha1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", default="en", help="Target language code (default: en)")
    parser.add_argument("--out", type=Path, help="Output .bin path (default: build/efficus_<lang>.bin)")
    parser.add_argument("--cue", type=Path, help="Output .cue path (default: <out>.cue)")
    parser.add_argument("--work", type=Path, help="Optional staging directory (default: temporary directory)")
    parser.add_argument("--verify-identity", action="store_true", help="Fail unless output SHA-1 matches rom.sha1")
    parser.add_argument("--marker", action="store_true", help="Marker build: every string shows its id (build/efficus_marker)")
    parser.add_argument("--qa", type=Path, help="JSON {id: text} replacing single lines, for measuring boxes")
    args = parser.parse_args()

    t0 = time.monotonic()
    text = insert.marker() if args.marker else insert.translated()
    if args.qa:
        text |= json.loads(args.qa.read_text(encoding="utf-8"))
    out_bin, out_cue, digest = build(
        lang="marker" if args.marker else args.lang,
        text=text,
        out_bin=args.out,
        out_cue=args.cue,
        work_dir=args.work,
        verify_identity=args.verify_identity,
    )
    dt = time.monotonic() - t0
    print(f"built {out_bin} ({out_bin.stat().st_size} bytes, sha1 {digest}) + {out_cue.name} in {dt:.2f}s")


if __name__ == "__main__":
    main()
