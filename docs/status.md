# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon). Script text done; graphics codecs done; graphics-text survey started (rows G1-G21 in
  `docs/re/graphics.md`). Most rows still need their screen confirmed, which needs the phase-2 debug tool.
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
  1. Finish the survey's loose ends: the 15 non-LZ system-1 entries (flag 00 / 7F), the 64 KB system-2 blocks at
     $7F:0000, the source of the kanji 削 終 空 最初 on the name-entry / file-select screens, and the string
     tables behind the small fonts (G6, G15, G16, G20).
  2. Debug tool (phase 2): warp to scenes; the event VM ($E1:3B87 message opcode, picture opcode -> $E1:5AF6 ->
     $80:F636) and story flags. Then confirm each survey row's screen with a zoomed shot.
  3. Identity build + marker build (phases 3, 5): relocation of the 6 regions, English font / VWF spike.
- **Opening route:** `tools/routes/opening.txt` with `--mash 40` (title -> new game -> name entry -> dialogue).
- **Session tools (not in git):** Shinonome 12 = sparse clone of github.com/9fans/plan9port font/shinonome;
  kuromoji = clone of github.com/takuyaa/kuromoji.js (pip/npm registries were unreachable on 2026-11-04).
- **Open bugs:** none.
- **Repo:** github.com/lasombra49/zero4-champ-rrz-english (private).
- **Waiting on the user:** nothing.
