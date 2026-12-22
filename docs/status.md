# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 setup passed 2026-12-22). Last build: none.
- **Done:** repo wired (hooks, `rom.sha1`, check, doctor); PCSX-Redux upstream nightly boots the original disc to the title with scripted input and Lua (`emu.py --selfcheck`); `tools/routes/boot.txt` reaches the title in ~4 s.
- **Next:** phase 1: unpack the disc with `tools/mkpsxiso/`, look for an earlier patch, then text encoding, pointers, compression, control codes and the graphics-text survey into `docs/re/`. Character list to verify: `glossary.md`.
- **Known so far:** developer/publisher Genki, 1998, dating sim with an animated opening. The title logo already reads "efficus"; its Japanese parts are 〜エフィカス〜 and この想いを君に・・・.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Windows Defender blocks the qa-2 PCSX-Redux fork (`Trojan:Script/Wacatac.C!ml`). It ran headless twice here before the block. The detection is unexplained, neither confirmed nor cleared: please check that release. This repo uses the upstream nightly (D9); if you clear the fork, `fetch_emu.py pcsx --force` brings it back for faster runs.
  - Keyboard input in the emulator's window is not verified (unattended run); scripted input is.
