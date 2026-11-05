# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon) done for script text; next: graphics-text survey, then phase 2 (debug tool).
- **Done:**
  - Repo seeded from the RR translation (commit 5cae514 there): glossary, style reference, decisions D1-D20,
    subagent types and briefs. RR's game-specific tools moved to `tools/rr/` (reference only).
  - Dump pinned (`rom.sha1`): HiROM FastROM, 3 MB, battery SRAM, no DSP. Boots in Mesen 2.2.1.
  - Encoding, fonts, text VM and control codes, global message table: `docs/re/text.md`. `tbl/jp.tbl` from
    `tools/re/mktbl.py`; all 1338 used kanji read and context-checked (`tbl/kanji.tsv`).
  - Inventory (`tools/inventory.py`): 4510 entries (2 unused), 4228 segments incl. 2 orphans, 6 regions, 207 KB.
  - Extraction (`tools/extract.py`) -> script/ (47 files); roundtrip test (`tests/test_roundtrip.py`) and an
    RR-Z lint (`tools/lint.py`: Japanese left, control codes kept, terms.json) run by `tools/check.py` and the
    committed pre-commit hook (`tools/hooks/`, proven to reject a broken commit).
- **Next:**
  1. Graphics-text survey (title, menus, HUD, race screens, shops): list every tile-drawn Japanese element
     (docs/re/graphics.md). The file-select "SELECT FILE" is already English.
  2. Debug tool (phase 2): warp to scenes; the event VM ($E1:3B87 is its message opcode) and story flags.
  3. Identity build + marker build (phases 3, 5): relocation of the 6 regions, English font / VWF spike.
- **Opening route:** `tools/routes/opening.txt` with `--mash 40` (title -> new game -> name entry -> dialogue).
- **Session tools (not in git):** Shinonome 12 = sparse clone of github.com/9fans/plan9port font/shinonome;
  kuromoji = clone of github.com/takuyaa/kuromoji.js (pip/npm registries were unreachable on 2026-11-04).
- **Open bugs:** none.
- **Repo:** github.com/lasombra49/zero4-champ-rrz-english (private).
- **Waiting on the user:** nothing.
