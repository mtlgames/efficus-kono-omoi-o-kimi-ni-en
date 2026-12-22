# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `setup.md`: Windows Defender flagged PCSX-Redux qa-2's `pcsx-redux.exe` (`Trojan:Script/Wacatac.C!ml`) on 2026-12-22 when a PowerShell script started its GUI, after two clean headless runs; same detection in `../next-king-koi-no-sennen-oukoku-en` that morning. `fetch_emu.py` can't pin an upstream nightly on Windows, so build 1047 was unzipped by hand from its distrib.app URL.
- `setup.md`: hashing or scanning another repo's `tools/pcsx/pcsx-redux.exe` can make Defender act on that copy too: leave sibling copies alone.
