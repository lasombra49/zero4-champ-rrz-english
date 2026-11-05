# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1 (recon) done. Story research done and its questions ruled (D21-D26, 2026-11-05). Next: phase 2
  (debug tool).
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
  - Story research (2026-11-05): the whole script read in address order (main story 0DF000-0F4A29, RPG
    0C0000-0CEFFF, mini stories 0D0000-0DF755) + Japanese sources -> `docs/synopsis.md` (10-chapter plot,
    reveals, RPG plot, mini-story list), RR-Z section in `docs/style-reference.md` (era, jokes, voice table for
    ~30 speakers), RR-Z additions in `glossary.md`. Work dump: `work/read/clean.txt` (regenerate: see the
    synopsis header; not in git).
  - User rulings D21-D26 (Gan-san, demons, horse names as read, Religion / Sak, real pop-culture references,
    salesman patter for friendly Kansai speakers) in glossary, style reference, synopsis and `tools/terms.json`
    (honorific rule now skips Gan-san / Tomo-chan; bans "yoma" and "Sack"; requires the new key names).
- **Next:**
  1. Debug tool (phase 2). Survey items left for it: confirm each graphics row's screen; the strings drawn with
     the small fonts (G6, G15, G16, G20); pin 削 in sys1 #86; map each mini-story title to its car. Tool: warp to scenes; the event VM ($E1:3B87 message opcode, picture opcode -> $E1:5AF6 ->
     $80:F636) and story flags. Then confirm each survey row's screen with a zoomed shot.
  2. Identity build + marker build (phases 3, 5): relocation of the 6 regions, English font / VWF spike.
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
