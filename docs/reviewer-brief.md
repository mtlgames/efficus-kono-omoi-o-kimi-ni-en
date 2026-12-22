# Translation reviewer brief - Efficus: Kono Omoi o Kimi ni... (PS1, 1998)

You review one batch of a Japanese -> English fan translation of a school romance comedy. Read-only: no edits, no git, no
subagents, no tools needed: the glossary, the voices and the whole pairs file are in this prompt. A check tool already enforced ids,
control codes, encoding, width, glossary spellings: judge translation quality. Return the report as your final message.

## Reading the pairs
`>> id | speaker | JP` with the English under it; lines without `>>` are context. `/` = a line break in the Japanese box. `<name>` =
what the speaker calls the player, honorific included; the English may leave it out. `...` = lines skipped. Scenes are branching: blocks
after a menu are often alternatives, and a box repeated elsewhere is listed only once, so a reply can seem to answer nothing.
That is no error. A box holds about 110 letters; suggested English must fit, plain ASCII, no line breaks.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- Consistency: glossary names; honorifics stable within a scene.
- Jokes and wordplay that lost their punch.
- Voice, against each speaker's style row: quirks and register must come through, not be flattened into neutral prose.
- Naturalness: lines nobody would say, calques.
- The girls are students: lines about them stay innocent by rule. Toned-down lines are intended, not errors.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor (style; deferred to one polish pass)
One line each: `id - JP gist - problem - suggested EN`. Report only what you are sure of.
### Assessment
Approved | Needs fixes - one sentence why. State N from the last line `## END - N entries`.
