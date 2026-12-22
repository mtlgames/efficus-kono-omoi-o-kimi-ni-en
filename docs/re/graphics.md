# Graphics-text survey

Per D5 (`docs/decisions.md`): translate all titles, menus, banners, and cards; keep the original logo only if it has no official English version. Here the title logo already reads `efficus`, so only its Japanese subtitle/katakana parts are localized.

All `FILES.FAD` VRAM sheets and `WALL.FAD` were rendered and visually inspected on 2026-12-22.

## Japanese graphics found (`FILES.FAD`)

| # | Screen / Asset | Source location(s) | Format / VRAM rect | Japanese elements | Duplicate check | Status |
|---|---|---|---|---|---|---|
| G1 | Title screen | `FILES[11]` e0 | 16bpp `320x240` (`384,0`) | `〜エフィカス〜`, `この想いを君に・・・` (keep `efficus` & `© 1998 Genki`) | 1 copy | pending redraw (phase 6) |
| G2 | Shared HUD / name-entry buttons | `FILES[0]` e2, `FILES[10]` e1, `FILES[20]` e1, `FILES[21]` e1, `FILES[22]` e1 | 4bpp `256x256` (`320,256,64,256`) | `料金`, `デートスポット`, `ひらカナ`, `漢字`, `決定`, `姓`, `名`, `あだな` (verified live on state 25!), small kana icons (`あ`..? check with palette) | **5 identical** (`d54e738578e498b6`) | pending redraw (phase 6) |
| G3 | Shared HUD variant | `FILES[12]` e0 | 4bpp `256x256` (`320,256,64,256`) | Same as G2 except **39 bytes differ at rows 150-159** (`姓` slot replaced) | 1 copy (`63d7b3f013ada10e`) | pending inspect + redraw (phase 6) |
| G4 | Mobile / Save / Load / Calendar UI | `FILES[12]` e4, `FILES[14]` | 8bpp `768x256` (`640,0,384,256`) | `セーブ`, `データ`, `ロード` (`SUN..SAT`, `OCTOBER..DECEMBER` already English) | **2 identical** (`e3e1b67faca48b67`) | pending redraw (phase 6) |
| G5 | Options Menu labels | `FILES[12]` e5, `FILES[13]` | 8bpp `768x256` (`512,256,384,256`) | `デフォルト`(x2), `サウンド`(x2), `メッセージスピード`(x2), `ボイス`(x2), `ステレオ`, `グラフィック`(x2), `アウトプット`(x2), `モノラル`, `速い`, `普通`, `ふつう`, character names `朱美`/`まりあ`/`夏樹`/`悦子`/`泉`/`遥`/`絵美`/`柊子`/`智恵`/`恵` (`SE`/`BGM`/`EXIT`/`OPTION`/`YES`/`NO`/`ON`/`OFF` already English) | **2 identical** (`02b77c2049529ffb`) | pending redraw (phase 6) |
| G6 | 3D town map building signs | `FILES[4]` e1 | 8bpp `384x256` (`832,256,192,256`) | `田中商店`, `エフィカス商店街`, vertical shop signs (`パンの店`, etc.) | check `F2..F6` | pending decision/redraw (phase 6) |

## Already English (verified on contact sheet)
- `FILES[11]` e2 (`960,256,64,256`): `press start` + repeating tile pattern.
- `FILES[25]` e0 (`512,256,256,256`): Genki logo.
- `FILES[37]` e0 (`768,256,64,256`): credits `efficus` logo.
- `FILES[27..36]`: 10 gallery thumbnail sheets (640x256 8bpp).

## Still to inspect in-game / phase 2-6
- `FILES[2..6]` remaining 3D town textures (`F2_e2`, `F2_e3`, `F3_e3`, `F3_e4`, `F4_e0`, `F5_e4`, `F6_e4`) — zoom check for any shop/street signs.
- `FILES[16..18]` (non-VRAM raw blocks, 31+164+40 sectors) — identify role in phase 2/5.
- `KBG.FAD` (119 backgrounds), `EVENT.FAD` (161 event CGs), `POSE.FAD` (148 sprites) — check any signage or cards encountered during phase 2/8 warping and tour.
- `WALL.FAD` (6 tile/floor/cloud/effect textures) — verified no text on rendered sheet.
- `EFFI37K.STR` (opening FMV, ~125 s) — check whether voiced/Japanese credits appear; note D3/D5 & `patchaudit.py` carry limit before touching STR.
- Check mid-game screens via phase-2 debug warp (chapter/date cards, endings, credits, game over, omake/gallery) for any missed graphic text.
