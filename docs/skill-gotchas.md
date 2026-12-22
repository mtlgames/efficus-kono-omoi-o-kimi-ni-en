# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `setup.md`: Windows Defender flagged PCSX-Redux qa-2's `pcsx-redux.exe` (`Trojan:Script/Wacatac.C!ml`) on 2026-12-22 when a PowerShell script started its GUI, after two clean headless runs; same detection in `../next-king-koi-no-sennen-oukoku-en` that morning. `fetch_emu.py` can't pin an upstream nightly on Windows, so build 1047 was unzipped by hand from its distrib.app URL.
- `setup.md`: hashing or scanning another repo's `tools/pcsx/pcsx-redux.exe` can make Defender act on that copy too: leave sibling copies alone.
- `translation.md` §Review: a verdict written by hand after edits is worth nothing: only `qa_gate.py verdict REPORT.md` output counts, and every changed chapter goes back to the review agent. Tick polish items with `tools/polish_tick.py`, which compares with `script/` (11 of 147 hand-ticked "fixed" items had never been changed).
- `platform-ps1.md`: give every armips `.area` a fill (`.area END - ., 0`): without it the replaced routine's tail stays behind as dead code, and a "does anything jump into the hook" test reports its branches.
- `pipeline.md` §Checks: a disc's raw diff says little once archives move; `romdiff.check` per decoded record, plus "the set of changed records equals the set the build means to write", catches both a stray write and a skipped table.
- `SKILL.md` §Phases: `$SKILL` in a `docs/status.json` check is notation, not a variable: write the resolved marketplace path, harnesses run the string as it is.
- `references/platform-ps1.md`: old saves show their names in two places: the save block (repair on load) and the copy in the save header that the slot list draws; fix both, and test with a save made on the original disc.
