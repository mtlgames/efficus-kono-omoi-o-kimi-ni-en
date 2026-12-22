"""Boot a disc to the title and fail on a black screen: smoke.py [CUE] (default: the original in rom/)."""
import os
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
cue = sys.argv[1] if len(sys.argv) > 1 else "rom/Efficus - Kono Omoi o Kimi ni... (Japan).cue"
sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"), cue, "--out", "work/qa/smoke",
                         "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT).returncode)
