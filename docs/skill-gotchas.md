# Skill gotchas

- `graphics.md` §Survey: look through every movie too (`str2352.py` + ffmpeg, one contact sheet): the logo with its Japanese subtitle sat in the opening FMV and was found only at release, because the tour warps past it.
- `platform-ps1.md` §FMV: `tools/mdec.py` here is a small numpy MDEC v3 reader and writer that keeps untouched blocks bit for bit; mkpsxiso puts in the EDC/ECC of changed `mixed` (2336-byte) sectors itself (`tools/debug/edc.py` checks it).
- `emulator-qa.md` §Debug tool: a warp that jumps into a script by writing over its first two words loops forever when the target is word 0 or 1: leave those entries to the game. Jump into scenes only at the script's own jump-table targets, or the background of the scene before it is missing and the screen is garbage.

One line each: the skill reference file it belongs in, then the fact.

- `setup.md`: Windows Defender flagged PCSX-Redux qa-2's `pcsx-redux.exe` (`Trojan:Script/Wacatac.C!ml`) on 2026-12-22 when a PowerShell script started its GUI, after two clean headless runs; same detection in `../next-king-koi-no-sennen-oukoku-en` that morning. `fetch_emu.py` can't pin an upstream nightly on Windows, so build 1047 was unzipped by hand from its distrib.app URL.
- `setup.md`: hashing or scanning another repo's `tools/pcsx/pcsx-redux.exe` can make Defender act on that copy too: leave sibling copies alone.
- `translation.md` §Review: a verdict written by hand after edits is worth nothing: only `qa_gate.py verdict REPORT.md` output counts, and every changed chapter goes back to the review agent. Tick polish items with `tools/polish_tick.py`, which compares with `script/` (11 of 147 hand-ticked "fixed" items had never been changed).
- `platform-ps1.md`: give every armips `.area` a fill (`.area END - ., 0`): without it the replaced routine's tail stays behind as dead code, and a "does anything jump into the hook" test reports its branches.
- `pipeline.md` §Checks: a disc's raw diff says little once archives move; `romdiff.check` per decoded record, plus "the set of changed records equals the set the build means to write", catches both a stray write and a skipped table.
- `SKILL.md` §Phases: `$SKILL` in a `docs/status.json` check is notation, not a variable: write the resolved marketplace path, harnesses run the string as it is.
- `references/platform-ps1.md`: old saves show their names in two places: the save block (repair on load) and the copy in the save header that the slot list draws; fix both, and test with a save made on the original disc.
- `assets/release.py`: the xdelta `-C` search had not finished a 670 MB disc after 12 minutes; `-W 33554432 -I 0` takes about 1 minute and passes `patchaudit.py`.
- `qa_gate.py init`: without `--glob "*.png"` sheets with other names are left out with no warning; compare its sheet count with the folder's.
