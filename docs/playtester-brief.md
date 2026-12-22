# Playtester brief - Efficus: Kono Omoi o Kimi ni... (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the repo, no git,
no subagents. The moment you find an issue, append its checklist line (format under Report) to `SESSION/report.md` with
your file-write tool, so it survives if your run stops early; then return the whole report as your final message. If the
write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own per start, a goal, and one or more start states (`--state`).
- Turn budget (default 80 calls over all your sessions). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names and terms (read it in parts of at most 100 lines: long output comes back cut).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.
- `script/box/<script>.json` holds the Japanese and the English of every text box: search it (`grep`) before you call a
  line's meaning wrong.

## The loop
`$SKILL` = output of `python tools/skill.py`. Run everything from the repo root.
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --state STATE --wait 60     # once: from a start state
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --wait 1100                 # once: from a cold boot
python -X utf8 $SKILL/scripts/play.py SESSION circle                                # press circle, wait 60 frames
python -X utf8 $SKILL/scripts/play.py SESSION "right*45"                            # hold right 45 frames (walk)
python -X utf8 $SKILL/scripts/play.py SESSION circle circle circle circle circle circle --gap 110 --every 55
python -X utf8 $SKILL/scripts/play.py SESSION --back 2                              # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (and sheets of 12 frames with `--every`). Read the PNG, then decide the next press. Never
read a PNG in the same batch of tool calls as the command that makes it. A call can wait for a free emulator slot: give it
a timeout of 300 s.
- **Circle confirms, cross cancels.** A press while text is typing finishes the page; the pink arrow under the text
  means the page is complete and circle turns it.
- Dialogue: 6 to 10 circles per call with `--gap 110 --every 55`, and read every sheet it prints. A choice waits for
  you, but a batch of circles picks its first line: when a sheet shows a choice, go `--back 1` and come up to it with
  fewer presses, then choose on purpose. Try the other answers too (`--back`) when the budget allows: does each reply fit?
- Some pages (cutscenes, the ending) turn by themselves.
- Town and school maps: the hero walks with the d-pad; circle or up in front of a building goes in. Buttons and labels
  show the place's name.
- Bedroom: left/right moves between things in the room (calendar, phone, bed ...), circle uses one.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try cross, start, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## Not bugs
- The start states jump into a scene with a debug tool: the date may read 10/01, the player is called Dota Genki
  (nickname Genki-kun), a scene may speak of things that "already happened", and the picture behind the first box may be
  black or garbled until the scene loads its own. A garbled picture that stays after the scene changes is a bug.
- From an event start state the name plate and the page arrow can have wrong colours, and a date (`scena_30`..`scena_37`)
  turns to garbage or stops after the spot is chosen. The original disc does the same from the same warp: not a bug.
  Dates are played by phoning a girl from `evening.psx` and meeting her on the day.
- The page arrow covers the end of a full third line: the original's place for it.
- Honorifics stay (-san, -kun, -sensei). Given name first.
- Voices and songs are Japanese. The opening movie is out of scope.
- The name-entry cursor frame overlaps the next letter.
- Text is proportional; short lines are normal.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a
  page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a wrong speaker on the name plate, a menu label
  that doesn't say what the option does (check by choosing it), a choice whose answer doesn't match the question, a
  reply that doesn't follow from the line before.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Report
### Route
What you reached per session, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Name the session before the step when you have
several (`akemi_1944 step 0012`). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage, wrong
name), wording (reads badly, misleading). Report only what you saw in a shot.
### Notes
Controls and screens learned, for the next playtester.
