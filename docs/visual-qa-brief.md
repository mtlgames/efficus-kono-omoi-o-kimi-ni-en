# Visual-QA reviewer brief - Efficus: Kono Omoi o Kimi ni... (PS1, 1998)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

Sheets hold full 320x240 frames of one route in playing order (left to right, top to bottom); `text_*` sheets hold enlarged
dialogue boxes of one script on black (the tour shows them without a background). With a twin, the left half is the English
build and the right half the original disc, played with the same keys.

## Judge
An `issue` is any of:
- Japanese still visible, in a box, a menu, a sign or a picture (exceptions below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its box, a label, a name plate;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence with nothing after it, a stray full stop or a
  one-word last line where the words would fit better;
- an empty box where text belongs (compare with the original);
- a cursor or icon covering a letter; two choices joined on one line; text left over from the previous screen; Japanese
  pixels left beside English; a redrawn sign or label that looks pasted on (wrong colour, slant, hard rectangle);
- a list whose entries open a detail view with no opened entry on the sheet;
- a name that differs from the glossary, or a label that makes no sense for what the screen shows.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade, a cursor caught mid-blink, a scene still loading after a warp, a black background;
- anything identical in the original's frame: a wrong picture behind the text, an empty calendar, a frame that shows a
  different moment because the English text took more or fewer key presses. Sheets of a pair can drift apart: judge the English;
- the pink "next" arrow over the third line of a box (it can hide a dot or the lower half of a heart), the date and time over the scene: the original's;
- the phone number `##$-%%#`: the original's;
- `date_place`: a date spot's name sits 8 px left of the middle once the player has browsed to it: the original's (measured);
- read at full size and found clean, though small on a sheet: the "Price" and "Date Spot" labels of `date_place`, the red
  "Efficus Arcade" arch of `town_4`, the red Latin logo "hits" on the PDA's casing;
- the "Is this OK?" box over the save list, its choices drawn on the rows that show through: the original's;
- a black frame with a few dotted lines after an event ends: the town map loading, the same on the original;
- name entry: the hollow cursor on a name is the original's 16 px frame, wider than one English letter, so its edge crosses the
  next letter (its layer and scale were tried: the game draws it behind the window or ignores the scale); both tabs open the
  one letter grid;
- also read at full size: the "Konan Airport" roof sign, the short name under the portraits of `phone`, "Iwasaki Books";
  the drawn waves under "BIG CATCH" (`credits_tomoe`); the snow and the faint smear above "cus" of the logo in `opening`;
- `text_fields` shows the town map's lines in the dialogue box: their second and third lines start 32 px further right there,
  because the map's own box starts them 32 px too far left (measured; see `docs/bugs.md`, haruka_day 0015);
  the grey vertical sign at the bottom left of `town_4` is one of the smudged ones;
- calendar days showing an event over a date mark: made by the test (it fills every day);
- the hero standing on roofs, walls or grass in `town_*`: the test puts him there to show every part of the map;
- Japanese kept on purpose: smudged strokes on posters, notice boards, the shrine plaque and `元` tents of the town map; writing
  cut off by the picture's edge or too small to read in scenery; the memory-card screen's full-width Latin letters;
- `stress_*`: the widest names a player can type (Yamamoto, Thompson, eight `W`) or one-letter ones (O, I, J): odd to read, but
  they must fit everywhere. `name_wide`: the name entry stops taking letters when a name is too wide.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
