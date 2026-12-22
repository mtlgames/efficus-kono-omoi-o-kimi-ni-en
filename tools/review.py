"""Independent review of translated batches or story chapters with the review agent the harness names (it overrides D8), several at a time.

    python -X utf8 tools/review.py b048 b049 ..                 pairs + report in work/review/<batch>.txt / .report.md
    python -X utf8 tools/review.py --story work/qa/story/chapters/05_shuko_events.txt ..   report beside work/review/

The agent gets everything in its prompt: brief, glossary, voices (and the synopsis for a chapter), then the text.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/review"
AGENT = "claude:claude-opus-5-6:high"
PARALLEL = 8


def review(source: Path, docs: list[str]) -> str:
    report = OUT / f"{source.stem}.report.md"
    prompt = "\n\n".join(f"===== {p} =====\n{(ROOT / p).read_text(encoding='utf-8')}" for p in docs)
    prompt += f"\n\n===== TEXT TO REVIEW: {source.name} =====\n{source.read_text(encoding='utf-8')}"
    run = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/review_agent.py", AGENT, "--out", str(report)],
                         input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    return f"{source.stem}: " + (str(report.relative_to(ROOT)) if run.returncode == 0 else f"FAILED {run.stderr.strip()[-300:]}")


def main(args: list[str]) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    story = args[:1] == ["--story"]
    docs = [f"docs/{'story-' * story}reviewer-brief.md", "glossary.md", "docs/style-reference.md"] + ["docs/synopsis.md"] * story
    sources = [Path(a) for a in args[1:]] if story else [OUT / f"{b}.txt" for b in args]
    if not story:
        for b, path in zip(args, sources):
            subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", b, "--out", str(path.relative_to(ROOT))],
                           cwd=ROOT, check=True, capture_output=True)
    with ThreadPoolExecutor(PARALLEL) as pool:
        lines = list(pool.map(lambda s: review(s, docs), sources))
    print("\n".join(lines))
    return any("FAILED" in x for x in lines)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
