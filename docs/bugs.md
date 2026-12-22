# Bugs

Tick `- [x] (fixed in <build>)` once re-checked on the new build. Playtest sessions are in `work/playtest/<session>/` (step
NNNN: `.png`, `.sheetK.png`, `.sstate`, presses in `log.tsv`).

## 2026-12-22 playtest of the release candidate, every route

### Fixed
- [x] boot_1 0016 - name entry: the letter that fills the last name erased it and drew the first name twice (`asm/names.asm`; screen tour row `name_full`)
- [x] boot_1 0028 - name entry: the `.` key was blank, its glyph sits in the part of the font the English letters took (`tools/font.py`; `test_every_letter_of_the_name_grid_shows`)
- [x] tomoe_36BC 0009, izumi_e2B94 0008, natsuki_19DC 0005 - credits: the sepia stills are separate small copies and still had Japanese signs (`signs.credits_stills`; rows `credits_*`)
- [x] haruka_day 0015 - map box: second and third lines began 32 px too far left, off the screen, in seven lines (`test_map_box_lines_are_indented`; seen with the new text in memory)
- [x] shuko_day 0030 - PDA map: "Outskirts" ran past its plate, "Residential" too; now "Suburbs", and all three area names are centred (rows `pda_map2..4`)
- [x] opening movie: the logo's reading and subtitle were Japanese (`tools/movie.py`; row `opening`)
- [x] megumi_22_24D8 0009, maria_2030 0010, late_xmas 0002, etsuko_115C 0015 - no full stop after "Press SELECT to exit without saving"
- [x] maria_2030 0007, haruka_48DC 0011 - credits: "DREAMIN WITH YOU" without its apostrophe
- [x] haruka_phone 0008, akemi_date 0001, dates1_a 0009 - booking a date said "on day 2"; now "on the 2nd" (`day_ordinal` in `asm/names.asm`; row `phone_booked`)
- [x] haruka_1A58 0006, maria_08C0 0004, shared_16_1714 0003 (s16.1BE4) - wording
- [x] akemi_day 0014 (s01.016C), izumi_e2250 0004 (s23.23DC, s23.24A0), late_omake 0001 ("Event") - wording

### The original does the same (seen on the Japanese disc), left alone
- The page arrow bobs over the third line of a full box.
- A box with more lines than three scrolls the first away before the arrow; the English never has more lines than the Japanese.
- The first school morning shows `10/01 TUE` until class starts, then `THU`.
- A free date spot costs `¥ 0,000`: fixed digits.
- shuko_3390 0002 (s18.392C): empty name plate; the Japanese line has no speaker either.
- Bedroom menu: the money figure touches the first line and covers the cursor (sheet `work/qa/sheets_jp/phone.png`).
- After the lonely ending the Extras list all ten girls, but none opens.

### Only from the debug start states, on both discs
- Dates started inside their script (`scena_30`..`scena_38`), `scena_19_23EC`, and the talk on the map after `scena_26_0554`: garbage picture, empty box, freeze. Same for touching Shuko at GAKUEN station after a `town_map` warp (izumi_mk).
- Events started in the middle: name plate and page arrow in wrong colours until the scene ends.

### Left as it is
- emi_0B2C 0005 - the name tag on Emi's gym shirt reads 水木 (Mizuki): part of the character drawing; the owner may want it redrawn.
- emi_konan 0007 - a small smudged town sign (`木村`): G7 in `docs/re/graphics.md`.
- dates1_a 0030 - the station sign spells KOUNAN, the text Konan: the sign's Latin letters are the original's.
- shared_16_1714 0002 - choices not selected are grey: the original's colour.
- late_om3 0003 - Akemi's picture label is milder than the Japanese (D16).
- etsuko_0718b 0005 - the quiz asks for heights (D17).
