# Graphics-text survey

Per D5 (`docs/decisions.md`): translate all titles, menus, banners, and cards; keep the original logo only if it has no official English version. Here the title logo already reads `efficus`, so only its Japanese subtitle/katakana parts are localized.

All `FILES.FAD` VRAM sheets and `WALL.FAD` were rendered and visually inspected on 2026-12-22.

## Japanese graphics found (`FILES.FAD`)

| # | Screen / Asset | Source location(s) | Format / VRAM rect | Japanese elements | Duplicate check | Status |
|---|---|---|---|---|---|---|
| G1 | Title screen | `FILES[11]` e0 | 16bpp `320x240` (`384,0`) | `〜エフィカス〜`, `この想いを君に・・・` (keep `efficus` & `© 1998 Genki`) | 1 copy | redrawn (`tools/gfx.py`) |
| G2 | Shared HUD / name-entry buttons | `FILES[0]` e2, `FILES[10]` e1, `FILES[20]` e1, `FILES[21]` e1, `FILES[22]` e1 | 4bpp `256x256` (`320,256,64,256`) | `料金`, `デートスポット`, `ひらカナ`, `漢字`, `決定`, `姓`, `名`, `あだな` (verified live on state 25!), small kana icons (`あ`..? check with palette) | **5 identical** (`d54e738578e498b6`) | redrawn (`tools/gfx.py`) |
| G3 | Shared HUD variant | `FILES[12]` e0 | 4bpp `256x256` (`320,256,64,256`) | Same as G2 except **39 bytes differ at rows 150-159** (`姓` slot replaced) | 1 copy (`63d7b3f013ada10e`) | redrawn (`tools/gfx.py`) |
| G4 | Mobile / Save / Load / Calendar UI | `FILES[12]` e4, `FILES[14]` | 4bpp `1536x256` (`640,0,384,256`) | `セーブ`, `データ`, `ロード` (`SUN..SAT`, `OCTOBER..DECEMBER` already English) | **2 identical** (`e3e1b67faca48b67`) | redrawn (`tools/gfx.py`) |
| G5 | Options Menu labels | `FILES[12]` e5, `FILES[13]` | 4bpp `1536x256` (`512,256,384,256`) | `デフォルト`(x2), `サウンド`(x2), `メッセージスピード`(x2), `ボイス`(x2), `ステレオ`, `グラフィック`(x2), `アウトプット`(x2), `モノラル`, `速い`, `普通`, `ふつう`, character names `朱美`/`まりあ`/`夏樹`/`悦子`/`泉`/`遥`/`絵美`/`柊子`/`智恵`/`恵` (`SE`/`BGM`/`EXIT`/`OPTION`/`YES`/`NO`/`ON`/`OFF` already English) | **2 identical** (`02b77c2049529ffb`) | redrawn (`tools/gfx.py`) |
| G6 | Town map signs | `FILES[4]` e0, e1; `FILES[2]` e2; `FILES[3]` e3 | 4bpp, cut by the EXE's sprite records (`tools/sprites.py`) | `港南亭`, `岩崎書店`, `港南市立図書館`, `運動公園`, `温水プール`, `エフィカス商店街`, `田中商店`, `中村商店`, `パンの店`, `カラオケ`, `大バーゲン`, `広東`, `港南空港`, `エフィカスまんじゅう` | one copy each | redrawn (`tools/gfx.py`) |
| G7 | Unreadable or decorative signs | `FILES[4]` e1 (two hanging signs of smudges), `FILES[2]`/`[3]` posters, notice boards, shrine plaque, `元` tents | 4bpp | smudged strokes a few pixels high | - | kept Japanese: nothing legible to translate (D11) |
| G8 | Room names in kana (`おんがく`, `としょ`, ..) | `FILES[5]` e4 = `FILES[6]` e4 | 4bpp tiles | 20 room names | 2 identical | kept Japanese: never drawn (no cell of the school tilemap and no sprite record uses these tiles; the rooms show no sign in the game) (D11) |
| G9 | Signs in event pictures | `EVENT[30]`, `[69]`, `[102]`, `[113]`, `[116]`, `[117]`, `[140]` | 16bpp `320x240` | `カラオケ`, `ガンバレ!`, `大漁`, `麻雀`, `カラオケパブ`, `ビデオ`, `デートクラブ`, `受付`, `居酒屋 紅番` | `[30]`, `[69]`, `[102]`, `[116]`, `[117]` again as sepia stills in the credits: `FILES[27..36]`, raw, 100 stills of 160x120 at 8bpp (ten a sheet, five across, 256 px apart), palette 3 of `FILES[37]` e1 | redrawn (`tools/signs.py`, `gfx/signs.tsv`; the stills are derived from the redrawn pictures) |
| G10 | Signs in backgrounds | `KBG[19]`, `[34]`, `[44]`, `[53]`, `[55]` | 8bpp `320x240` | `港南公園`, `OA-サプライ`, `和平`, `元祖 たこ焼`, `焼ソバ`, `エフィカスまんじゅう` | one copy each | redrawn (`tools/signs.py`, `gfx/signs.tsv`) |
| G11 | Scenery writing that can't be read or is cut off | `EVENT[5]`, `[46]`, `[47]`, `[101]`, `[102]` (cut signs, `サービス`), `[116]` (letters behind Izumi), `[143]`, `[155]`; `KBG[20]` (night), `[115]`; notices, book spines, shelf labels in 40 others | - | strokes, lanterns behind hair, letters cut by the picture's edge | - | kept Japanese (D13) |
| G12 | Logo in the opening movie | `EFFI37K.STR` frames 236..307 (shrinking, snow in front) and 1629..1881 (still) | MDEC v3, 15 fps | the same two lines as G1: `〜エフィカス〜`, `この想いを君に・・・` | shown twice | redrawn (`tools/movie.py`, `tools/mdec.py`: only the changed 8x8 blocks are encoded again); the rest of the movie has no Japanese writing |

To see any of them in the running game, load `tools/debug/picture.lua` after `warp.lua` (`EV=30 KBG=19`); all 12 redrawn ones
were seen that way on 2026-12-22 (`work/qa/shots/signs/sheet.png`).
All 161 `EVENT.FAD` pictures and 118 `KBG.FAD` backgrounds were read by the review agent on 2026-12-22 (`work/qa/bg/out_*.md`);
G9..G11 are what it found.

## Already English (verified on contact sheet)
- `FILES[11]` e2 (`960,256,64,256`): `press start` + repeating tile pattern.
- `FILES[25]` e0 (`512,256,256,256`): Genki logo.
- `FILES[37]` e0 (`768,256,64,256`): credits `efficus` logo.

## Inspected, nothing to redraw
- `FILES[17]`, `FILES[18]`: data tables, not graphics; their text (profiles, phone calls) is translated in `script/files_17.json`, `script/files_18.json`.
- `EFFI37K.STR` (opening FMV, ~125 s): the theme song only, no spoken lines or credits, just the `efficus` logo at both ends (phase 6 review, decoded with ffmpeg).
- `KBG.FAD` (119 backgrounds), `EVENT.FAD` (161 event pictures): every picture rendered and read in phase 8; what has writing is G9..G11.
- `POSE.FAD` (148 characters): every sheet rendered in phase 8, no writing. A record is pointers and part lists up to `0x1000`, then
  8bpp pages 256 px wide.
- `WALL.FAD` (6 tile/floor/cloud/effect textures): no writing.
- `FILES[16]` (31 sectors, raw): a tile map (6-byte cells of palette and texture position), no pixels.
