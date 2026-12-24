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
| D8 | 2026-12-22 | Review agent | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high` (harness setting; it wins over this file; `gemini-helium-high` up to phase 6 round 2), run with the skill's `review_agent.py`. |
| D9 | 2026-12-22 | Emulator build | qa-2 fork (`fetch_emu.py` default), upstream nightly | Upstream nightly build 1047: Windows Defender blocks qa-2's `pcsx-redux.exe` as `Trojan:Script/Wacatac.C!ml`. Cause not established; clearing it is the owner's call (same ruling as D7 in `../next-king-koi-no-sennen-oukoku-en`). Costs speed, and Lua exec/read/write hooks need `--debugger`. |
| D10 | 2026-12-22 | Publishing | - | Runs end at a built and verified release zip: never `gh release create`, never change the repo's visibility. |
| D11 | 2026-12-22 | Exceptions to D5: G7, G8 (`docs/re/graphics.md`) | redraw, keep Japanese | Agent's default, not the owner's ruling: kept as they are. G7 is smudged strokes with nothing legible to translate; G8 (20 room names in kana) is never drawn by the game. |
| D12 | 2026-12-22 | Name tags missing in the Japanese game (`s24.1984`, `s30.0874`, `s32.0CD4`, `s35.4544`), and a player's aside in Tomoe's box (`s19.1518`) | add a tag, leave as in the original | Agent's default: left untagged like the original. The four have no name-tag word to repoint (`tools/insert.py` can only correct one), and the neighbouring lines make the speaker clear; in `s19.1518` the parentheses mark the thought. |
| D13 | 2026-12-22 | Writing in pictures that can't be read or is cut off (G11 in `docs/re/graphics.md`) | redraw, keep Japanese | Agent's default: kept. Every legible sign is redrawn (G9, G10); the rest is strokes, letters behind hair or cut by the picture's edge. |
| D14 | 2026-12-22 | Player names too wide for their places on screen | let them overflow, smaller font, refuse the letter | Agent's default: the name entry stops taking letters at 71 px (last, first) and 96 px (nickname). "Yamamoto" and "Thompson" fit; eight `W` don't. |
| D15 | 2026-12-22 | Theme song of the opening movie, ending song | subtitles, leave as they are | Agent's default: no lyric subtitles. The skill asks for subtitles on voiced movies; this one has a song and no spoken line, and there is no source for the lyrics at hand. Its logo is redrawn (G12 in `docs/re/graphics.md`). |
| D16 | 2026-12-22 | Extras label 水着なおし (one of Akemi's event pictures) | literal ("Fixing Her Swimsuit"), mild | Agent's default: "Day at the Pool♥". She is a high-school student and the literal label draws the eye to her body; the picture itself is unchanged. |
| D17 | 2026-12-22 | Etsuko's quiz (s27.0BF4): it asks for the added-up bust sizes of three high-school girls | literal, another question | Agent's default: it asks for their heights, with new numbers. The girls are minors. No profile or other line in the game states a height, so nothing contradicts the answer (490 cm). |
| D18 | 2026-12-25 | Publishing v1.0 | - | The user asked for it: repo made public, release v1.0 created, then `tools/clean.py`. D10 still holds for later versions: publish only when the user asks. |
