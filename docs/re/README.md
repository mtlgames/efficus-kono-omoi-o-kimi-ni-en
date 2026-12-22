# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven:

- **verified** - proven by disassembly, byte-level table check, decoded known string, or rendered asset.
- **guess** - plausible pattern not yet verified in-game or by disassembly.

Addresses are for the dump in `rom.sha1` (`SLPS_015.49`, SHA-1 `57716a177cf4e4cc226c73388a560a190e8cc47e` for `.bin`).

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | Disc layout, `SLPS_015.49` header, `.FAD` container format, all 8 EXE `(sector, count)` tables, `POSE.FAD`, `STR`/`XA` | verified (`.FAD` tables & headers); `POSE.FAD` interior partially guessed |
| [text.md](text.md) | Shift-JIS encoding, custom 16x16 4bpp font (`FILES[0]`), `sjis_to_glyph` (`0x80039C74`), special codes, `SCENA.FAD` bytecode, `FILES.FAD` & EXE strings | verified |
| [engine.md](engine.md) | English engine patch: 1-byte proportional text, memory map, size limits | verified on the marker build |
| [graphics.md](graphics.md) | Graphics-text survey across `FILES.FAD`, duplicate SHA-1s, `F0_e2` vs `F12_e0` diff, title/UI/options/save/town signs, uninspected assets | verified for `FILES.FAD` & `WALL.FAD`; `KBG`/`EVENT`/`POSE`/`STR` noted for QA |
