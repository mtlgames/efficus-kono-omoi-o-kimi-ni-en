# Disc layout and archive formats

## Prior work check (verified: web search 2026-12-22)
No existing English patch, public romhacking project, or dedicated extraction tool was found for *Efficus: Kono Omoi o Kimi ni...* (Genki, 1998, PS1, `SLPS_015.49`).

## Disc contents (verified: `dumpsxiso -l`)
Single `MODE2/2352` track, unpacked cleanly with `tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe`.

- `SYSTEM.CNF` (68 B): `BOOT = cdrom:\SLPS_015.49;1`, `TCB = 4`, `EVENT = 16`, `STACK = 801fff00`.
- `SLPS_015.49` (575,488 B / `0x8C800`): PS-X EXE.
  - `pc0 = 0x8006EDF4`, `gp0 = 0x00000000`
  - `t_addr = 0x80020000`, `t_size = 0x0008C000` (end `0x800AC000`)
  - File offset <-> RAM address: `ram = 0x80020000 - 0x800 + file_off` (base `0x8001F800` for `.open` in armips).
- `BGM.FAD` (6,127,616 B, 2,992 sectors)
- `EVENT.FAD` (25,059,328 B, 12,236 sectors)
- `FILES.FAD` (8,634,368 B, 4,216 sectors)
- `KBG.FAD` (17,010,688 B, 8,306 sectors)
- `POSE.FAD` (42,860,544 B, 20,928 sectors)
- `SCENA.FAD` (1,347,584 B, 658 sectors)
- `SE.FAD` (10,397,696 B, 5,077 sectors)
- `WALL.FAD` (466,944 B, 228 sectors)
- `VOICE_A.XA`, `VOICE_E.XA`, `VOICE_H.XA`, `VOICE_I.XA`, `VOICE_K.XA`, `VOICE_M.XA`, `VOICE_N.XA`, `VOICE_O.XA`, `VOICE_S.XA`, `VOICE_T.XA` (voiced dialogue XA streams, one per character initial).
- `ENDING37.XA` (42,814,208 B, 18,328 x 2336 B sectors, ~122.2 s @ 2x) — ending song/audio.
- `EFFI37K.STR` (43,940,160 B, 18,810 x 2336 B sectors, ~125.4 s @ 2x) — opening FMV movie (`320x240` header `40 01 f0 00`).
- `OUTFILE/OUTDATA1.BIN`, `OUTDATA2.BIN`, `OUTDATA3.BIN` (9,437,184 B = `0x900000` each): all-zero dummy padding files.

## Standard `.FAD` record format (verified: parsed all 42 `SCENA`, 6 `WALL`, 119 `KBG`, 161 `EVENT`, 53 `BGM`, 148 `SE`, and structured `FILES` records with 0 errors)
Each record starts on a 2048-byte sector boundary:
```
u32 hdr_size          // 4 + N*12 + 8 (always 0x18 for N=1, 0x24 for N=2, 0x48 for N=5, ...)
struct entry[N] {
    u32 dest_addr     // 0x00000000 = VRAM upload (8-byte RECT {u16 x,y,w,h} + raw pixels)
                      // 0x80xxxxxx = RAM load address
    u32 size          // byte length of payload
    u32 next_offset   // byte offset from record start to next entry's payload, or 0 for last entry
}
u8  pad[8]            // always all 0x00
// followed immediately by concatenated entry payloads, padded to 2048-byte sector boundary
```
Exceptions:
- `FILES.FAD` entries `[13..18]` and `[27..36]` have no `.FAD` header (raw VRAM upload rects `{x, y, w, h} + pixels`, or raw data for `[16..18]`).
- `POSE.FAD` uses a different container (`u32 count = 5; u32 ...` with `0x801Axxxx` pointers; interior not yet parsed).

## Compression (verified)
No compression was found in `SCENA.FAD`, `FILES.FAD` text/font/UI records, or `SLPS_015.49`. All text and UI VRAM sheets are stored uncompressed.

## EXE archive directory and `(sector, count)` tables (verified: byte match + `lui 0x800A` xref)
File path struct array starts at file `0x81B60` (`RAM 0x800A1360`, stride `0x6C`, holds `CdlFILE` strings `\EVENT.FAD;1`, `\BGM.FAD;1`, `\FILES.FAD;1`, `\WALL.FAD;1`, `\SCENA.FAD;1`, `\KBG.FAD;1`, `\POSE.FAD;1`, `\SE.FAD;1`, `\VOICE_*.XA;1`, `\ENDING37.XA;1`, `\EFFI37K.STR;1`).

Each archive has a contiguous table of `struct { u16 start_sector; u16 sector_count; }` in `SLPS_015.49`:

| Archive | EXE file offset | RAM address | Entries | Total sectors | Notes |
|---|---|---|---|---|---|
| `EVENT.FAD` | `0x824C8` | `0x800A1CC8` | 161 | 12,236 | code refs `0x800A1CC4` (1-based) and `0x800A1CC8` |
| `BGM.FAD` | `0x8274C` | `0x800A1F4C` | 53 | 2,992 | |
| `FILES.FAD` | `0x82820` | `0x800A2020` | 42 | 4,216 | covers sectors 0..4215 completely |
| `WALL.FAD` | `0x828C8` | `0x800A20C8` | 6 | 228 | code refs `0x800A20C4` (1-based) |
| `SCENA.FAD` | `0x828E0` | `0x800A20E0` | 42 | 658 | all load to `0x801E8000` |
| `KBG.FAD` | `0x82988` | `0x800A2188` | 119 | 8,306 | code refs `0x800A2184` (1-based) |
| `POSE.FAD` | `0x82B64` | `0x800A2364` | 148 | 20,928 | code refs `0x800A2360` (1-based) |
| `SE.FAD` | `0x82DB4` | `0x800A25B4` | 148 | 5,077 | |

Because every archive record is indexed by this table, `SCENA.FAD` and `FILES.FAD` records can grow freely across sector boundaries as long as their `(start_sector, sector_count)` entries in `SLPS_015.49` are updated (and any RAM buffer limit at `0x801E8000` is respected).

## Free space / RAM notes
- `SCENA.FAD` records all load at `0x801E8000` (largest original payload is `SCENA[36]` at `0x14B10` bytes -> ends at `0x801FCB10`, right near stack/top of RAM `0x801FFF00`! Check real max buffer size before growing `SCENA[36]`/`[37]` in phase 5!).
- `SLPS_015.49` ends at `0x800AC000`. Check heap/BSS boundaries in phase 2/5 before placing code hooks or relocated strings.
