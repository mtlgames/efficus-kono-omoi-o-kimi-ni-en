"""Run the skill's doctor.py with these args, so a check needs no shell to expand "$(python tools/skill.py)"."""
import os
import subprocess
import sys

from skill import SCRIPTS

sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), *sys.argv[1:]]).returncode)
