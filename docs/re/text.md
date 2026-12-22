# Text encoding, font, and script format

## Encoding (verified: decoded known strings + `sjis_to_glyph` disassembly)
All text across `SCENA.FAD`, `FILES.FAD`, and `SLPS_015.49` is **uncompressed Shift-JIS** (CP932), null-terminated (`\x00`, typically even-aligned / `\x00\x00` padded in `SCENA.FAD` string pools).

## Custom font (`FILES.FAD[0]`, verified: parsed + rendered glyphs)
- **Charset lookup table:** `FILES.FAD[0]` entry 1, file offset `0x8050`, size `0xF90` (1,992 x `u16` little-endian Shift-JIS entries), loaded to RAM **`0x8011F000`**.
  - `1,977` used entries (`0x000..0x7B8`), `1,970` unique Shift-JIS codes (`0x8140` fullwidth space x7, `0x8F9C` `除` at indices 865 and 1946), followed by `15` free `0xFFFF` slots.
  - Fullwidth ASCII already exists at indices `161..222` (`0..9`, `A..Z`, `a..z`).
- **Font bitmap:** `FILES.FAD[0]` entry 3, file offset `0x10FE8`, size `0x3E800` (256,000 B = **2,000 x 128 B**), loaded to RAM **`0x800E0000`**.
  - Format: **16x16, 4bpp** (128 bytes/glyph, low nibble = left pixel). Only palette indices `0..4` are used (0 = transparent, 1 = white fill, 2..4 = antialiased blue-white shading).
- **CLUT:** `FILES.FAD[0]` entry 4, file offset `0x4F7E8`, size `0x200`, loaded to RAM **`0x80010000`**. Palette 0 begins: `(0,0,0), (248,248,248), (200,224,248), (144,200,248), (96,176,248), (48,152,248)`.

## `sjis_to_glyph` (`0x80039C74`, verified: disassembled + xref)
```c
// file 0x1A474, RAM 0x80039C74
uint16_t sjis_to_glyph(const uint8_t *s) {
    uint16_t *tbl = (uint16_t *)0x8011F000;
    uint16_t ch = *(uint16_t *)s;  // lhu (little-endian!)
    for (uint16_t i = 0; i < 0x801 && tbl[i] != 0xFFFF; i++) {
        if (tbl[i] == ch) {
            if (i == 0xF5) return 0x5E;  // '＊' (0x8196) -> 'ソ' (0x835C)
            return i;
        }
    }
    return 0xFF;  // blank fallback
}
```
Only **5 call sites** exist in `SLPS_015.49`:
- `0x80046E9C` (main dialogue/message renderer)
- `0x8004955C` (name/placeholder insertion path)
- `0x80063074`, `0x80063090`, `0x800630DC` (player-name conversion, 5 chars)

Because this is a custom bitmap font with a single lookup routine, Phase 5 can add 1-byte ASCII + proportional widths (VWF) cleanly by hooking `0x80039C74` and the glyph-draw routine, and repurposing unused kanji slots in `0x800E0000`.

## Special Shift-JIS codes & custom glyphs (verified: bitmap ASCII art + `0x80046E9C`/`0x8004955C` disassembly + `SCENA.FAD` counts)
| Glyph idx | SJIS (BE) | Char | Meaning | SCENA count | Notes |
|---|---|---|---|---|---|
| `0xF0` (240) | `0x81F4` | `♪` | Eighth note | common | custom 16x16 icon |
| `0xF1` (241) | `0x8740` | `①` | Anime sigh puff | 1,242 | custom 16x16 icon |
| `0xF2` (242) | `0x8741` | `②` | Anime sweat drops | 776 | custom 16x16 icon |
| `0xF3` (243) | `0x8742` | `③` | Heart (`♥`) | 272 | custom 16x16 icon |
| `0xF4` (244) | `0x81A7` | `〒` | **Newline** | 26,962 | blank glyph |
| `0xF5` (245) | `0x8196` | `＊` | Remaps to `0x5E` (`ソ`, `0x835C`) | 0 (in text) | workaround for C Shift-JIS `0x5C` backslash escape (e.g. `パ＊コンショップ`) |
| `0xF6` (246) | `0x8197` | `＠` | **Player FIRST name** | 205 | RAM `0x800B5538`, max 4 chars (`sltiu $v0, $v1, 4`) |
| `0xF7` (247) | `0x818F` | `￥` | **Player LAST name** | 133 | RAM `0x800AC538`, max 4 chars |
| `0xF8` (248) | `0x8184` | `＞` | **Player FULL name / nickname** | 35 | RAM `0x800AC510` |

Note: `0x8193` (`％`, 5), `0x8144` (`．`, 4), `0x8146` (`：`, 3), `0x8195` (`＆`, 2) also occur in `SCENA.FAD` and are valid font glyphs. Single-byte ASCII `km` (`0x6B`, `0x6D`) occurs in 4 `SCENA` lines (`SCENA[19]`, `SCENA[21]`). Five Shift-JIS symbols appear in EXE/`FILES` text outside the font table: `0x8151` (`＿`, blank spacer in EXE menus and `FILES[12]e7[29]`), plus credits markers `0x8192` (`￡`, 11), `0x8182` (`≠`, 10), `0x8191` (`￠`, 9), and `0x8159` (`〆`, 1) in `FILES[37]e2`.

## `SCENA.FAD` bytecode & string layout (verified across all 42 records)
Each record loads to `0x801E8000` and has 3 contiguous sections (all offsets relative to payload start `0`):
1. **Bytecode** (`0x0000 .. code_end`): 32-bit little-endian instructions. Known offset-bearing opcodes (high byte):
   - `0x37`: pointer into **tail** 4-byte data structs (pose/expression/voice metadata — verified in `SCENA[0]` & `SCENA[14]`)
   - `0x3C`: jump/call target inside bytecode
   - `0x42`: **speaker name** string offset (`0x8197` `＠` for player)
   - `0x43`: **dialogue line** string offset
   - `0x47`: **choice option** string offset
   *(Other top opcodes seen: `0x41`, `0x39`, `0x48`, `0x40`, `0x35`, `0x30`, `0x33`, `0x96`, `0x52`, `0xA2`, `0x50`, `0x45`, `0xA6`, `0x46`, `0x22` — verify exact roles during Phase 4 extractor/rebuilder work so no internal offset is missed.)*
2. **String pool** (`code_end .. tail_start`): even-aligned null-terminated Shift-JIS strings.
3. **Tail data** (`tail_start .. end`): 4-byte records referenced by `0x37`.

Total across `SCENA.FAD` + `FILES[20..22].e2` (verified by `tests/test_extract.py` with 0 gaps, 0 overlaps, 0 anomalies):
- 42 `SCENA` records (`SCENA[29]` is pure non-text animation/camera bytecode, `0x1ACC` B; `SCENA[28]` has trailing binary metadata with no `0x37` refs).
- **30,883 unique pointer-strings** across 44 bytecode scripts (41 `SCENA` + 3 `FILES`), 53,654 instruction refs (`0x43`-only: 28,301; `0x47`: 2,314; `0x42`-only: 231; shared `0x42`+`0x43`: 37). All 1,681 unique 2-byte Shift-JIS chars exist in the font table.
- Route overview:
  - `[0]` Morning walk to school
  - `[1]`, `[2]`, `[38]`, `[39]` Short stubs
  - `[3..12]` 10 character daily/route scripts
  - `[13..17]` Morning / Kyoto school trip / prologue events
  - `[18..27]` 10 character special events
  - `[28]` Ball game tournament
  - `[29]` Non-text data (`0x1ACC` B)
  - `[30..37]` 8 heroines' date scripts
  - `[40]`, `[41]` Morning/ending & Christmas events

## Other text locations (verified)
| Source | Dest RAM | Size | Content |
|---|---|---|---|
| `FILES[12]` e7 | `0x8018E900` | `0xDA8` | Janitor (市井悦子) fixed-width null-padded strings (`92 x 38 B` exact) |
| `FILES[19]` e45 | `0x00000000` | `0x364` | Name-entry character grid (73 null-separated chunks, 5 chars/row; trailing `0x1A` EOF byte) |
| `FILES[20]` e2 | `0x801E8000` | `0x35DC` | Bytecode script (prologue; `0x42`=260, `0x43`=375, `0x47`=4, `0x37`=93) |
| `FILES[21]` e2 | `0x801E8000` | `0x608` | Bytecode script (part-time job; `0x42`=44, `0x43`=41) |
| `FILES[22]` e2 | `0x801E8000` | `0x26AC` | Bytecode script (end of term; `0x42`=208, `0x43`=289, `0x47`=2) |
| `FILES[23]` e0 | `0x8019F000` | `0x5C0` | Date location records (`24 x 48 B`: 32 B name + 16 B cost/meta) + binary matrix at `0x480` |
| `FILES[26]` e0 | `0x80178000` | `0x3834` | Omake / Gallery labels (`654 x 22 B` exact, 456 non-empty) |
| `FILES[37]` e2 | `0x80178000` | `0xF4C` | Credits (`103 x 38 B` + 2 trailing zero bytes; markers `￡`/`≠`/`￠`/`〆`) |
| `FILES[40]` e0 | `0x80190000` | `0x6E0` | Header table (`0x000..0x17F`) + Date spot menu (`43 x 32 B` at `0x180`) |
| `FILES[41]` e0 | `0x80160000` | `0x61C` | Memory card messages (`41 x 38 B` + 6 trailing zero bytes) |
| `SLPS_015.49` `0x01224..0x02125` | `0x80020A24..` | ~`0xF00` | UI, menus (`始めから`/`続きから`), profile labels, heroine names (short/call/full/wide), mobile/phone/date strings, save titles, name prompt |
| `SLPS_015.49` `0x811D0..0x8181D` | `0x800A09D0..` | ~`0x640` | Part-time job prompts, hallway encounters (`15 x 0x32 B` at `0x81380`), random event lines |
| `SLPS_015.49` `0x86948..0x86A4B` | `0x800A6148..` | ~`0x104` | Default player name (`堂田` / `元気` / `げんきくん`, Dota Genki / Genki-kun) + hiragana name-entry grid (`9 x 20 B` at `0x869A0`) |
| `SLPS_015.49` `0x8C388..0x8C3ED` | `0x800ABB88..` | ~`0x66` | `.sdata` labels (`おまけ`, `郊外`, `住宅地`, `Ｔ`/`？？`/`Ｂ`/`Ｗ`/`Ｈ`/`１..５`, `寝る`) |

Save-card strings (`SLPS_015.49`): `BISLPS-01549efcsclr`, `BISLPS-01549efficus` (ASCII IDs — do NOT translate!), `エフィカス　シナリオデータ`, `エフィカス　クリアデータ`.

## Character readings (verified via Japanese Wikipedia; cross-check in-game during QA)
- 深見 柊子 — Shuko Fukami (middle sister, 2-C)
- 深見 恵 — Megumi Fukami (eldest sister, university English 3rd year)
- 深見 遥 — Haruka Fukami (youngest sister, middle school 2-A)
- 青木 朱美 — Akemi Aoki (2-C)
- 岡田 智恵 — Tomoe Okada (2-C)
- 五百蔵 夏樹 — Natsuki Ioroi (2-C, hidden transfer student)
- 酒井 泉 — Izumi Sakai (university English 3rd year)
- 水木 絵美 — Emi Mizuki (middle school 2-A)
- 倉田 まりあ — Maria Kurata (English teacher, 2-C homeroom)
- 市井 悦子 — Etsuko Ichii (school janitor)
- Default player name: 堂田 元気 / げんきくん (Genki Dota / Genki-kun)
