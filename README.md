# Efficus: Kono Omoi o Kimi ni... English translation

Unofficial English fan translation of **Efficus: Kono Omoi o Kimi ni...** (PlayStation, Genki, 1998): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (all ten routes, dates, school events, phone calls) | Translated |
| Menus, options, calendar, profiles, gallery, save screens | Translated |
| Title screen, buttons, map signs, readable signs in pictures | Translated |
| Name entry | English letters, up to what fits on screen |
| Credits | Translated |
| Songs and voice clips | Left in Japanese (the text of voiced lines is translated) |

Known issues: a few shop signs and posters in the background art stay as they are, because the original's are cut off or too
small to read; the name tag on Emi's gym shirt still reads 水木 (Mizuki); on the name-entry screen the cursor frame is wider than an English letter. Others: [Issues](../../issues).

Tested in PCSX-Redux, not on a real console. Start from a cold boot or a memory-card save, not from a savestate made on
another version.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/efficus-kono-omoi-o-kimi-ni-en
cd efficus-kono-omoi-o-kimi-ni-en
# copy your dump to: rom/Efficus - Kono Omoi o Kimi ni... (Japan).bin (and its .cue)
#   (671606544 bytes, SHA-1 57716a177cf4e4cc226c73388a560a190e8cc47e; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/efficus_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Genki's and is included only so
the translation can be checked against it. Efficus: Kono Omoi o Kimi ni... is (c) Genki; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
