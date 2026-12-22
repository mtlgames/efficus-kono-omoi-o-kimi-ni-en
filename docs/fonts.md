# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/FiraSans-Medium.ttf` | Fira Sans Medium 4.203, http://www.carrois.com (from the font's name table) | OFL 1.1 (`fonts/OFL-FiraSans.txt`) | yes, as rendered glyphs | all proportional text (`tools/font.py`, 14 px) | rendered to 16x16 4bpp cells |
