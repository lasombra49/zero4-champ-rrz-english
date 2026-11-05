# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon). Script text done; graphics codecs done; static graphics-text survey done (rows G1-G24 in
  `docs/re/graphics.md`); each row's screen gets confirmed with the phase-2 debug tool. Next: RR-Z story research.
- **Done:**
  - Repo seeded from the RR translation (commit 5cae514 there): glossary, style reference, decisions D1-D20,
    subagent types and briefs. RR's game-specific tools moved to `tools/rr/` (reference only).
  - Dump pinned (`rom.sha1`): HiROM FastROM, 3 MB, battery SRAM, no DSP. Boots in Mesen 2.2.1.
  - Encoding, fonts, text VM and control codes, global message table: `docs/re/text.md`. `tbl/jp.tbl` from
    `tools/re/mktbl.py`; all 1338 used kanji read and context-checked (`tbl/kanji.tsv`).
  - Inventory (`tools/inventory.py`): 4510 entries (2 unused), 4228 segments incl. 2 orphans, 6 regions, 207 KB.
  - Extraction (`tools/extract.py`) -> script/ (47 files); roundtrip test (`tests/test_roundtrip.py`) and an
    RR-Z lint (`tools/lint.py`) run by `tools/check.py` and the committed pre-commit hook (`tools/hooks/`).
  - Graphics (2026-11-05, `docs/re/graphics.md`): system 1 = table $C5:0000 + LZ ($81:8CDE, `tools/lz.py`);
    system 2 = table $D4:0000 ($80:F636, `tools/gfx2.py`: stored / LZSS / RR-style tile codec / LZ). Every block of
    both tables decodes (`tests/test_gfx.py`); full encoder roundtrips pass (`tools/lz.py test`, `tools/gfx2.py
    test`). Probes in `tools/lua/` (lzlog, dmalog, vramwr, vmlog, glyphlog); sweep sheets `tools/re/gfxsheet.py`.
  - File select + name entry are a bank-$84 module that copies the 8x16 font into VRAM as BG tiles (G1, G2).
- **Next:**
  1. Static survey done (rows G1-G24, every block of both tables decoded and looked at). Next by the agreed order:
     the RR-Z story research (below). Survey items left for phase 2: confirm each row's screen; the strings drawn
     with the small fonts (G6, G15, G16, G20); pin 削 in sys1 #86.
  2. Debug tool (phase 2): warp to scenes; the event VM ($E1:3B87 message opcode, picture opcode -> $E1:5AF6 ->
     $80:F636) and story flags. Then confirm each survey row's screen with a zoomed shot.
  3. Identity build + marker build (phases 3, 5): relocation of the 6 regions, English font / VWF spike.
- **Opening route:** `tools/routes/opening.txt` with `--mash 40` (title -> new game -> name entry -> dialogue).
- **Session tools (not in git):** Shinonome 12 = sparse clone of github.com/9fans/plan9port font/shinonome;
  kuromoji = clone of github.com/takuyaa/kuromoji.js (pip/npm registries were unreachable on 2026-11-04).
- **Open bugs:** none.
- **Repo:** github.com/lasombra49/zero4-champ-rrz-english (private).
- **Waiting on the user:** nothing.
- **Agreed order (user, 2026-11-04):** finish the graphics survey first; then, before any translating, the RR-Z
  story research: Japanese sources (Wikipedia, atwiki, blogs, period walkthroughs/reviews) + a full read of the
  extracted script -> plot outline, cast list, per-character voice notes in `docs/style-reference.md`, new names and
  terms in `glossary.md`, open questions for the user. The skim found an opening (student, Lisa at a disco, Harlem,
  Evo III), a fantasy RPG section (Randolph, Brian, Unibus, Tower of the Absolute) and a mahjong minigame that the
  RR-era notes don't cover.
