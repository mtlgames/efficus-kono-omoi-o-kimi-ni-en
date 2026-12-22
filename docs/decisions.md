# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's harness answer. |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English where it exists, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default). |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved, checkpoints included; run unattended under a harness. |
| D7 | 2026-12-22 | Saves / memory cards from the user | provided, none | None; build the debug tool. |
| D8 | 2026-12-22 | Review agent | claude, codex, opencode, antigravity | `antigravity:gemini-helium-high` (harness setting; it wins over this file), run with the skill's `review_agent.py`. |
| D9 | 2026-12-22 | Emulator build | qa-2 fork (`fetch_emu.py` default), upstream nightly | Upstream nightly build 1047: Windows Defender blocks qa-2's `pcsx-redux.exe` as `Trojan:Script/Wacatac.C!ml`. Cause not established; clearing it is the owner's call (same ruling as D7 in `../next-king-koi-no-sennen-oukoku-en`). Costs speed, and Lua exec/read/write hooks need `--debugger`. |
| D10 | 2026-12-22 | Publishing | - | Runs end at a built and verified release zip: never `gh release create`, never change the repo's visibility. |
