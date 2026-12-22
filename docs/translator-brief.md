# Translator brief - Efficus: Kono Omoi o Kimi ni... (PS1, 1998)

You translate part of the Japanese script of a school romance comedy into English for a fan patch. The player is a 2nd-year
high-school boy who transfers to a former girls' school.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents or write a script that translates.
Read files over ~4 KB in parts (Read with offset and limit, ~90 lines); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch; the top of `glossary.md` for rulings and terms.
3. The part of `docs/story-notes-a.md` (scripts f20-f22, s00, s13-s21, s28, s40, s41; voices of Shuko, Tomoe, Akemi, Natsuki) or
   `docs/story-notes-b.md` (s22-s27, dates s30-s37; Megumi, Izumi, Haruka, Emi, Maria, Etsuko) about your scripts and
   characters: plot, callbacks, puns with ideas, source typos. Daily scripts: s03 Shuko, s04 Tomoe, s05 Akemi, s06 Natsuki,
   s07 Megumi, s08 Izumi, s09 Haruka, s10 Emi, s11 Maria, s12 Etsuko.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. The first part of an id is the script. `/` marks where the Japanese box breaks
its lines: translate the box as one utterance. Blank form = a dialogue box; `choice` = one option the player picks (the
replies that follow answer the options in order, each its own branch). `# script .., scene ..` = a new scene; scenes are often
alternatives of each other. Speaker PLAYER is the hero; no speaker = the line before a menu, or the hero.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order, no `#` lines, no quotes around the text. Plain ASCII: straight quotes, `...`, `--`; plus ♪.
**Do not break lines**: the build wraps every box by itself. `{nl}` only where a break must fall (rare).

## Length
- Dialogue box: 3 lines of about 40 letters, so up to ~110 letters (`limit` "4 lines" etc. = that many lines).
  `<name>` takes ~13 letters, an icon ~2. Short is fine: a one-word line stays one word.
- `choice`: one line, at most ~34 letters. Other forms: `limit` = letters, one line.

## Codes
- `{sigh}` `{sweat}` `{heart}` ♪: keep each as often as the Japanese has it, where the feeling falls in English.
- `<name>` = what this speaker calls the player, honorific included ("Genki-kun", "Senpai", "Dota-kun"...). Put it where English wants
  it; you may leave one out where English would say "you", never add one. Never write `<name>-kun` or a/an before it. Prefer
  "Hey, <name>," over "<name>'s". A box can hold only a few pieces: if check says `<name> splits the box`, move it to the start or end.
- `{first}` `{last}` `{full}`: the player's first name, surname, nickname; copy exactly. 俺は{last}{first} = "I'm {first} {last}".
- `%s` stays, same count and order.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
`python -X utf8 tools/batches.py fit --id <id> "text"` tests one line. If a glossary hit is a false match (the word is used
in another sense) or English really wants a pronoun, still get the check to pass: work the name in naturally.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay
  so the joke still lands (no translator notes). It must read like lines someone would say, not like translated Japanese.
- Keep the speaker audible (style reference). A line any speaker could have said is a mistake.
- Vary stock phrases: なるほど, そうなんだ, へえ are not always "I see".
- Honorifics stay on names (-san, -chan, -kun, -sensei), Western name order. お兄ちゃん = Onii-chan, 恵お姉ちゃん = Megumi-oneechan,
  恵姉さん = Megumi-neesan, 先輩 = Senpai.
- Punctuation: 「」 -> "...", any run of … or ・ -> `...`, ！？ -> `!?`, ！！！ -> `!!!`, （…） thoughts -> (...). No ～ : stretch the word ("Sooo").
- **The girls are students (13-17).** Compliments and swimsuit talk stay innocent ("cute", "pretty", "looks great on you"). If a line is
  sexual about a student or dwells on her body, write a clean line with the same story function (being shy, wanting to look
  grown-up, teasing) and report `TONED: id - what changed`. The adults (Megumi, Izumi, Maria, Etsuko) may flirt as the
  Japanese does.

## Mistakes seen in reviews
(added as batches progress)

## Consistency
Never edit `glossary.md` or `tools/`. For a recurring name or term not in it, use the form in the story notes, else pick one, use it
consistently, and report it.

## Report (reply with only this)
Batches written and entry counts; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`, `TONED: id - note`.
