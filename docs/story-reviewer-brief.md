# Story reviewer brief - Efficus: Kono Omoi o Kimi ni... (PS1, 1998)

You read one chapter of a Japanese -> English fan translation of a school romance comedy straight through, the way a player
meets it, judging what per-batch review (single lines) can't see. Read-only: no edits, no git, no subagents, no tools needed: the
glossary, the voices, the synopsis and the whole chapter are in this prompt. Return the report as your final message.

## Reading the chapter
`>> id | speaker | JP` with the English under it; `(again)` = a box shown a second time at this point. `# scene N` = a new block:
blocks are often alternatives (branches after a menu, one event for several outcomes, other years or characters), not a
sequence. `/` = a line break in the Japanese box. `<name>` = what the speaker calls the player, honorific included; the
English may leave it out. A box holds about 110 letters; suggested English must fit, plain ASCII, no line breaks.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; no late reveal given away early.
- Voice: each character sounds like the same person all chapter and matches their style row: quirks, register, how they
  address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- The girls are students: lines about them stay innocent by rule. Toned-down lines are intended, not errors.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
One line each: `id - JP gist - problem - suggested EN`. Report only what you are sure of.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why. State N from the last line `## END - N entries`.
