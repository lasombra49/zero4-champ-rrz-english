# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** Step 0 (repo setup), started 2026-11-04.
- **Done:**
  - Repo seeded from the RR translation (commit 5cae514 there): glossary, style reference, decisions D1-D20,
    subagent types and briefs, build/lint/release tools (still RR-specific).
  - Dump pinned (`rom.sha1`): ｾﾞﾛﾖﾝﾁｬﾝﾌﾟRRZ, HiROM FastROM (map 0x31), 3 MB, ROM+RAM+battery, 8 KB SRAM, no DSP.
    RR is LoROM + DSP-1, so all bank/address code needs remapping.
  - Original boots in Mesen 2.2.1: title, attract demo, back to title (start alone does not leave the title loop).
- **Next:**
  1. Boot route into a new game; smoke passing on the original.
  2. Recon (phase 1): compare RR-Z with RR (font, encoding, control codes, pointer tables, print routine);
     record in `docs/re/`.
  3. Port tools one by one (check_rom paths, extract, tbl, build, lint); debug warp tool (phase 2).
- **Open bugs:** none.
- **Repo:** github.com/lasombra49/zero4-champ-rrz-english (private), pushed 2026-11-04.
- **Waiting on the user:** nothing.
