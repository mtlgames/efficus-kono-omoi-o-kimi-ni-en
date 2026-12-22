# English engine patch

Sources: `asm/engine.asm` (text), `asm/names.asm` (name entry), `tools/font.py` (codes, glyphs, widths), `tools/insert.py`
(strings). All verified on the marker build (`tools/debug/box_shots.py`, 21 boxes; all 41 `SCENA` text records draw).

## Text
- One byte per character (code list: `tools/font.py`), proportional: Fira Sans Medium 14 px in the original 16x16 cells.
- `draw_char` (`0x80046E7C`, dialogue `0x800471B4`) draws two letters per call, so typing speed stays close to the original.
- Lines are wrapped by the build (`dialogue.wrap`): as few lines as the box needs, then as even as possible.
- `text_px` is the one width routine: name plates, map labels and centred captions all size themselves with it.
- Still full-width, two bytes, 16 px: memory-card save titles (the console draws them) and the name-entry grid. `draw_char`
  turns full-width digits into `0`-`9`, except in strings at `0x800D50xx`, where only the grid copies its rows.
- Two screens draw a heroine's short name at a fixed x (phone list `0x80059A38`, pose viewer `0x800649C8`): `phone_name` and
  `pose_name` centre it. The clear-save prompts have seven copies of their x (`clear_prompts` in `asm/engine.asm`).
- Player names are ASCII bytes: `NAME_LAST` `0x800AC538` (8 bytes), `NAME_FIRST` `0x800B5538` (8), `NAME_FULL` `0x800AC510` (12).
  A warp skips name entry, so `warp.lua` fills in the defaults on patched builds.
- The name entry refuses a letter that makes a last or first name wider than 71 px or a nickname wider than 96 (`font.NAME_PX`):
  the columns are 72 px apart, the save list's bar ends there, and the line lint counts on it.
- A string that is only a name tag (the player's speaker plate) is written as its 1-byte code; `text_px` also measures the
  2-byte codes (`8197`, `818F`, `8184`).
- Saves from the Japanese disc hold names as glyph numbers (block `+0xA`: 4 + 4 + 6 u16) and Shift-JIS (`+1`, for the save
  list). `load_names` (`0x8004BB14`) and the save list (`0x8005210C`) put Dota / Genki / Genki-kun there instead.

## Memory map
| RAM | Holds | Limit |
|---|---|---|
| `0x801E8000`..`0x801FCB10` | one `SCENA` record: bytecode, strings | end of the largest original record (`SCENA[36]`); the stack is above |
| `0x80105800`..`0x80117000` | overflow strings of every script (font cells 1200..1759, kanji English never draws) | 71,680 bytes for all scripts together; the marker text uses 59,541 |
| `0x80117000`..`0x8011DC80` | English glyphs, from font cell 1760 | 224 codes |
| `0x8011F000` + 3564 | width table, after the shortened charset table | |
| `0x80120000`..`0x80135000` | read buffer: a `SCENA` record is read here, then copied to its address | `0x15000` bytes, header included |

- Script string offsets are 24-bit and signed in the patch: a negative one reaches the overflow area.
- A `SCENA` record must not grow past `0x15000` bytes. Longer ones overwrite live draw lists behind the read buffer: the game
  hangs in `DrawSync` (`0x800745C0`) after one fade step. So the overflow strings travel in the font record
  (`FILES[0]`, loaded once at boot), not in a second entry of the script record.
- Payload lengths must be a multiple of 4: the loader copies words.
