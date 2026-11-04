# Zero 4 Champ RR English translation

Unofficial English fan translation of **Zero 4 Champ RR** (ゼロヨンチャンプRR; Super Famicom, Media Rings, 1994): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.claude/agents/` | Subagent types (translator, reviewer, visual QA, playtester) with only the tools each needs. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/lasombra49/zero4-champ-rr-english
cd zero4-champ-rr-english
# copy your dump to: rom/Zero 4 Champ RR (Japan) (Rev 1).sfc
#   (2097152 bytes, SHA-1 18d1a25f6d05cd1969745816d4cfb134e6474da7; the build refuses any other dump, see rom.sha1)
# and build asar 1.91 into tools/asar/asar (AGENTS.md, "Fresh session setup")
python -X utf8 build.py                                # -> build/zero4rr_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
python -X utf8 tools/release.py --version 1.0         # full checks + patch + zip in release/ (never uploads)
```

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Media Rings' and is included only so
the translation can be checked against it. Zero 4 Champ RR is (c) 1994 Media Rings; this project is not affiliated
with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
