"""Print script boxes compactly: python -X utf8 tools/debug/show_boxes.py scena_18 [START [COUNT]] [--en]"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import dialogue

args = [a for a in sys.argv[1:] if a != "--en"]
start, count = (int(a) for a in (args[1:] + ["0", "60"][len(args) - 1:]))
scene = None
for e in dialogue.load()[args[0]][start:start + count]:
    if e["scene"] != scene:
        scene = e["scene"]
        print(f"# {scene}")
    print(e["id"], "[choice]" if e["box"] == "choice" else e["speaker"], e["jp"].replace("{nl}", "/"),
          *(["=>", e["en"]] if "--en" in sys.argv else []))
