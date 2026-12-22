# Efficus: Kono Omoi o Kimi ni... (PS1, Genki 1998) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: its SKILL.md); `python tools/skill.py` prints its folder. Read its SKILL.md and `references/platform-ps1.md` before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py` -> build/efficus_en.bin + .cue (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (every test file, `batches.py lint` and `width.py` at once, ~20 s; `tests/test_build.py` builds the disc and allows changes only where the build writes; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/smoke.py build/efficus_en.cue` (no argument: the original disc; wraps the skill's `emu.py` with `tools/routes/boot.txt`, ends on the title in ~4 s, shots in `work/qa/smoke`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom "rom/Efficus - Kono Omoi o Kimi ni... (Japan).cue" --warp tools/debug/warp.lua --out work/states --jobs 2 --sav-cases "work/saves/*.mcd" --sav-route "1400 -;6 start;350 -;6 start;250 -" --sav-flag 0x800ABCD6=0x01` (21 scenes + `clear.mcd`; string viewer: `tools/debug/string_viewer.lua` with `emu.py --debugger`)
- Marker:   `python -X utf8 tools/build.py --marker` -> build/efficus_marker.cue (every string shows its id, as wide as its box); `python -X utf8 tools/debug/box_shots.py [name ...]` photographs the boxes of `docs/boxes.tsv` on it (~2 min)
- Widths:   `python -X utf8 tools/width.py` (width gate: every group has a box and a shot, every English line fits in pixels)
- Tour:     `python -X utf8 tools/tour.py` (every line of text shown and read back from the screen, ~25 min, unchanged scripts skipped) and `python -X utf8 tools/screens.py [--jp] [name ...]` (menus, maps, scene openings of `tools/debug/screens.tsv`); sheets in `work/qa/sheets[_jp]`, verdicts by `vqa.py` with `docs/visual-qa-brief.md`
- Release:  `python -X utf8 tools/release.py --version X.Y` (xdelta vs the .bin + verify; written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Efficus - Kono Omoi o Kimi ni... (Japan).bin/.cue` (one MODE2/2352 track; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PCSX-Redux upstream nightly build 1047 in `tools/pcsx/` (gitignored; https://distrib.app/storage/assets/60f/b88/d42/9657645516c1c1d3b208d926f7e09571395f8562d970b8714d5cd2d/pcsx-redux-nightly-34300.20261213.10-x64.zip, unzipped by hand). Not `fetch_emu.py pcsx`: that fetches the qa-2 fork, which Windows Defender blocks (D9). Lua exec/read/write hooks need `emu.py --debugger`.
- Other tools, all gitignored and fetched with the skill's `fetch_emu.py` (`psx-bios`, `mkpsxiso`, `armips`, `xdelta3`): BIOS `tools/bios/scph5500.bin`, mkpsxiso/dumpsxiso 2.30 `tools/mkpsxiso/`, armips 0.11.0 `tools/armips/`, xdelta3 3.1.0 `tools/xdelta3/`. URLs: each folder's `SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Command output above ~4 KB comes back as a stub (context-mode): print less, or read files in parts.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
