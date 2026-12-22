# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 research and recon passed 2026-12-22). Last build: none.
- **Done:** repo wired (hooks, `rom.sha1`, check, doctor); PCSX-Redux upstream nightly boots original disc to title (`tools/routes/boot.txt`); disc unpacked to `work/disc` with `work/disc.xml`; full RE notes written in `docs/re/` ([disc.md](re/disc.md), [text.md](re/text.md), [graphics.md](re/graphics.md)); character readings verified in `glossary.md`.
- **Next:** phase 2: build the debug tool (`tools/debug/scenes.tsv` + warp Lua script using PCSX-Redux `--debugger`) to reach scenes, menus, date/omake/credits/options screens, and string viewer from cold boot.
- **Key facts:** no prior patch exists. Uncompressed Shift-JIS across `SCENA.FAD` (42 records, 30,277 unique ptr-strings, 677 KB), `FILES.FAD` (scripts `[20..22]`, janitor `[12] e7`, places `[23]`, omake `[26]`, credits `[37]`, dates `[40]`, memcard `[41]`), and `SLPS_015.49`. Custom 16x16 4bpp font in `FILES.FAD[0]` (`0x800E0000` bitmap, `0x8011F000` lookup table, `sjis_to_glyph` at `0x80039C74`, 5 callers). All 8 `.FAD` `(sector, count)` tables mapped in `SLPS_015.49` (`0x824C8..0x82FB4`). Special codes: `〒`=newline, `＠`=first name, `￥`=last name, `＞`=full name, `＊`->`ソ` (`0x5C` workaround), `①`/`②`/`③`=custom icons. Graphics survey found 6 Japanese UI/title/sign groups in `FILES.FAD` (including 5 identical copies of G2 + 1 variant G3, 2 copies each of G4 and G5).
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`). It ran headless twice here before the block. The detection is unexplained, neither confirmed nor cleared: please check that release. This repo uses the upstream nightly (D9); if you clear the fork, `fetch_emu.py pcsx --force` brings it back for faster runs.
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
