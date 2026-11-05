# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon), started 2026-11-04.
- **Done:**
  - Repo seeded from the RR translation (commit 5cae514 there): glossary, style reference, decisions D1-D20,
    subagent types and briefs, build/lint/release tools (still RR-specific; RR-only recon scripts dropped).
  - Dump pinned (`rom.sha1`): HiROM FastROM, 3 MB, battery SRAM, no DSP. Boots in Mesen 2.2.1.
  - Route to the opening dialogue (title -> new game -> name entry -> story, ~1900 frames with --mash 40):
    see the route string in docs/re/debug.md (to write) / this session's notes below.
  - Encoding, both fonts (1-byte 8x16 with A-Z a-z; kanji 12x12), text VM and its 26 control codes, the global
    message table at $CF:4A41 (~4510 pointers, 4227 messages, ~306 KB): `docs/re/text.md`. `tbl/jp.tbl` from
    `tools/re/mktbl.py` (kanji as {kNNN} until read). Decode -> encode is byte-exact on all 4227 messages.
  - Kanji: all 1338 glyphs the script uses read and context-checked (`tbl/kanji.tsv`, method in docs/re/text.md).
    The script now decodes fully readable Japanese.
- **Next:**
  1. Exact message-table length and non-text entries; text reached outside the table (menus, car/part names,
     graphics text survey).
  2. Port extract.py / check.py (roundtrip test) to RR-Z; debug warp tool (phase 2).
- **Session tools (not in git):** Shinonome 12 = sparse clone of github.com/9fans/plan9port font/shinonome;
  kuromoji = clone of github.com/takuyaa/kuromoji.js (pip/npm registries were unreachable on 2026-11-04).
- **Opening route** (emu.py --route-str, plus --mash 40): `500 -;6 start;120 -;6 start;120 -;6 a;200 -;6 a;200 -;6 a;300 -;6 a;30 -;6 a;30 -;6 a;30 -;6 start;200 -;6 a;200 -;6 start;200 -`
- **Open bugs:** none.
- **Repo:** github.com/lasombra49/zero4-champ-rrz-english (private).
- **Waiting on the user:** nothing.
