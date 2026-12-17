# Zero4 Champ RR-Z (SNES, 1995) English translation

Skill: translate-retro-game; `python3 tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work.
Sequel to Zero4 Champ RR: its finished translation (github.com/lasombra49/zero4-champ-rr-english, private) is the
base. Tools in `tools/` were copied from it and still target RR until each is ported (docs/status.md lists which).

## Commands (run from repo root)
- Check ROM: `python3 tools/check_rom.py`
- Check:   `python3 -X utf8 tools/check.py` (tests/ incl. the extraction roundtrip + `tools/lint.py`); the pre-commit
  hook runs it: `git config core.hooksPath tools/hooks` once per clone.
- Extract: `python3 -X utf8 tools/extract.py [--force]` -> script/m0000.json ... (100 table entries per file) + orphans.json.
  Inventory summary: `python3 -X utf8 tools/inventory.py`. Table: `python3 -X utf8 tools/re/mktbl.py` (from tbl/kanji.tsv).
- Smoke (original): `MESEN=$PWD/tools/mesen/Mesen python3 -X utf8 "$(python3 tools/skill.py)/scripts/emu.py" "rom/Zero 4 Champ RR-Z (Japan).sfc" --out work/qa/smoke --frames 3600 --shot-every 300 --sheet`;
  opening dialogue: `--route tools/routes/opening.txt --mash 40 --frames 3200`.
- Warp (works on the original and any build, no ROM patch): `python3 -X utf8 tools/debug/warp.py list`, then
  `warp.py NAME` (chNN chapter home, mNN mini story, s_EFxxxx scene, a friendly name from tools/debug/names.json,
  or a segment id; `--fine` for text inside flag-driven blocks), `warp.py sweep` (every scene's sheet),
  `warp.py regen` (chapter home states). Engine and limits: docs/re/events.md. Never ask the user to play to a scene.
  Event scripts: `python3 -X utf8 tools/re/evdis.py stats|scenes|dis ADDR`.
- Build: `python3 -X utf8 build.py` -> build/zero4rrz_en.sfc (4 MB). Release: `MESEN=$PWD/tools/mesen/Mesen python3 -X utf8 tools/release.py --version X.Y`
  (build, check, smoke, Japanese left, QA gates on work/qa/story + work/qa/sweep manifests and docs/polish.md, BPS made +
  re-applied, README, zip in release/). `--test` skips the gates for test patches; `--waive-review "REASON"` (only on the user's
  decision) skips the verdict check but names files normally and writes release/vX/gate_waiver.txt. Never publish without the user.

## Fresh session setup (nothing copyrighted is in git; the user attaches these)
- ROM -> `rom/Zero 4 Champ RR-Z (Japan).sfc` (SHA-1 in `rom.sha1`). No DSP chip: HiROM FastROM, 3 MB, battery SRAM.
- RR ROM for engine comparison (optional) -> `rom/Zero 4 Champ RR (Japan) (Rev 1).sfc` (SHA-1 18d1a25f6d05cd1969745816d4cfb134e6474da7).
- Mesen 2.2.1 Linux zip -> unzip into `tools/mesen/`; copy `tools/emu-config/mesen-settings.json` to `tools/mesen/settings.json`.
  Pass `MESEN=` since emu.py looks for Mesen.exe.
- Asar 1.91 (built 2026-11-05 on Linux from source; gcc/cmake are in the container) -> `tools/asar/asar` (Linux: `git clone --branch v1.91 https://github.com/RPGHacker/asar`, `cmake -S src -B b`,
  `cmake --build b`, copy `b/asar/bin/asar`).
- Skill: clone github.com/minhnhattonthat/translate-retro-game (RR-Z started at e519c00, 2026-11-04) and point
  `TRANSLATE_SKILL` at its `skills/translate-retro-game` (or symlink it to the default path `tools/skill.py` prints).

## Paths
- Text: `script/*.json` (one file per table; jp/en/max/list). Tables: `tbl/`. Engine: `asm/main.asm`. RE notes: `docs/re/`.
- Glossary: `glossary.md`. Voice, era, series canon, terminology: `docs/style-reference.md` (binding, carried over from RR).
  Plot, reveals, RPG and mini stories: `docs/synopsis.md` (on every translator brief's read list).
  Decisions: `docs/decisions.md` (RR's D1-D20 carry over; RR-Z rulings start at D21).

## Rulings
- QA records survive resets (user, 2026-12-16): after every review round (visual QA, story pass) run
  `python3 -X utf8 tools/qa_records.py save` and commit `qa-records/` (manifests, verdict TSVs, chunk lists; no
  screenshots). In a fresh workspace run `tools/qa_records.py restore` before any gate check.
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool or tools/fix.py; never sed/heredoc.
- Period-correct 1995 English (D8): the lint enforces terms; tone is reviewed by reading against the style reference.
- Names, terms and UI wording match RR's English wherever RR-Z reuses them.

## Status
`docs/status.md`: done, next, open bugs. Update it at the end of every session.
