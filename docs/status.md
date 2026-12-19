# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase (2026-11-13):** script fully translated (story, RPG, mini stories, Gambling Demon), graphics pass
  done incl. the Minigames mode. Agreed next steps (user, 2026-11-13): 1. graphics loose ends (done, see
  GRAPHICS PASS), 2. review of the Gambling Demon script (script/gamble/gamble.json), 3. per-chapter story
  pass + polish pass + mini-story visual QA, 4. port release tooling from RR (tools/rr/), 5. final sweep and a
  test patch for the user (never publish without the user). Older phase notes below are history.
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
  - Debug tool (2026-11-05): event VM decoded (`docs/re/events.md`); `tools/re/evdis.py` walks the scripts
    (2708 of 2812 message opcodes, 227 entry labels); `tools/debug/warp.py` + `warp.lua` (no ROM patch):
    ch00-ch18, m00-m14, s_EFxxxx scenes, friendly names (`tools/debug/names.json`), segment ids, `--fine` with
    the flag solver (enters at the real entry with the story flags the path needs). Sweep (2026-11-05): all
    215 entries reach their scene from a cold boot (the 2 chapter-18 scenes after the ch18 fix; chapter homes
    with mash 0); contact sheets in work/qa/warp/<name>/ (not in git; `warp.py sweep` regenerates, ~1.5 h). Asar 1.91 built from source into `tools/asar/` (not in git).
  - Builds (2026-11-05): `build.py --identity` byte-identical (tests/test_identity.py), `--reloc-jp` (text in
    $F0-$FF, ROM 4 MB), `--marker`, English build; VWF hooks ($D0:7014 / $D0:7031, asm/vwf.asm) and the English
    font from the game's own Latin glyphs (tools/mkfont.py, D7); second pointer table at $CC:06D2 rewritten.
  - Width gate (2026-11-05): marker sweep of all 234 entries, box per segment in `tools/boxes.json`
    (`tools/boxes.py`), nine box types measured with ruler lines (docs/re/text.md "Width gate").
    Non-text table entries: none left besides 3 placeholders (だみーメッセージ x2, だみーエネミー).
- **Next:**
  0. Translation (phase 6) under way: pilot approved by the user (2026-11-05, style reference "Approved
     pilot"). Tools: `tools/batches.py split|export|merge|status` (work/tl/: NAME.src.tsv with box and choice
     label positions, NAME.terms.md, NAME.tsv = id<TAB>English), `tools/fix.py` (checks), `tools/textfit.py`
     (build wraps paragraphs to each segment's box; `{p}` page break; `{x:N}` places choice labels).
     Done: pilot + main01-main29 = the whole main story, 2631 / 2631 (2026-11-05); lint clean; English
     build OK (259 KB of text in $F0-$FF); the ch16 home menu checked in-game (labels fit the 68 px panel).
     Kanji fixes found while translating: 45C 察 (was 票), 50A 質 (was 貢). Authoring: write {page} where
     the Japanese has {page} (lint compares codes), {p} for a new page break, {x:N} from the export's
     [choices] hint; menu lines are checked against the box width (textfit). Lint: {k102} (a circled mark,
     0EE961) is allowed; 0F21D6 (the "play Zero4 Champ RR" plug) is on the allow list.
     User rulings 2026-11-05: ball prices and the prize-counter count end in a drawn pachinko-ball mark
     `{ball}` (blank kanji slot 006 at $CF:906C, drawn by tools/mkfont.py KANJI_ART; 12 px; seen in-game on a
     test build); the menu panel is 70 px (remeasured), so the map shows "Wet Practice" / "Ice Practice";
     the villains' sexual undertone toward Yayoi is kept as in the Japanese (0F1C18, 0F1C2F, 0F2730, 0F35CE).
     Still to settle: "Reiko's" for レイコの事務所 ("Reiko's Office" is 72 px); Stealth district choice
     "1st..4th" (40 px slots; N-chome elsewhere).
     To check in visual QA: Gan-san's 0E3E8B showed the hero's portrait in one warp capture; the {k102}
     glyph in the English build; price-list alignment of "00 yen" / "00{ball}" after the number (the
     shop/map/prize menus can't be reached by warp yet: menu input from a warped home state is ignored).
     Batch review done (2026-11-05, user go-ahead): one reviewer subagent (sonnet) per batch, pilot +
     main01-29, brief `docs/reviewer-brief.md`, pairs from `tools/pairs.py` (work/review/). 22 Critical/
     Important fixes applied straight to script/ with tools/fix.py from work/review/fixes.tsv (the main??.tsv
     work files are NOT updated: never re-merge a main batch). Main ones: the funny-car/clown-car gag kept as
     a localisation (reviewer wanted the untranslatable harmonica pun) with Daisuke's reply clarified;
     "on steroids" (post-1995) replaced; Sayuri/Sasuke old-timer voice; Yayoi's "Brother dear"; Reiko's
     短気短足単細胞 triple as "Short-fused, short-legged and short on brains"; wrong addressee 0EF2E2,
     0F41FA, 0E899E. 124 Minors in `docs/polish.md` for the polish pass (incl. "cell phone" vs 1995 wording,
     staff "Mr. Akazawa"). Still owed before release: the per-chapter story pass (skill §Review).
     RPG windows measured (2026-11-05, docs/re/text.md "RPG windows"); build fix: the bank-$CC 16-bit
     pointer table (items, enemies, spells, item and car descriptions) is now packed in bank $CC (was junk in
     the English build, also the main game's item menu). Map label "Reiko's" kept (user didn't pick).
     RPG translation started: rpg01 done (Daisanji intro, Demon Eye, gil; 2721 segments translated in all),
     checked in-game (field box, battle bar). rpg02 onward has the RPG's UI screens (status, equip, party
     creation, item header: labels placed with full-width spaces -> author with {x:N}, now expanded in
     unmeasured windows too) and enemy / item / spell names (near table; keep names about <= 90 px: battle
     bar "{sub58} appeared!", command box 98 px). Look at each screen (Y menu from work/states/rpg_b1.mss)
     before writing its labels.
     RPG batches done: rpg01-rpg11 (names, items, equipment stats, arts, menus checked in-game, banners, B16,
     Sayuri's letter, car descriptions, arrival in the other world, Farmia: farm folk speak country English).
     Page-overflow fix (2026-11-05): 193 translated segments had pages whose authored {br} lines outgrew the
     box, so the build added unplanned waits; refit (author {br}s dropped where they overflowed, long pages
     split at sentence ends with {p}); the lint now flags any overflow; menus are never paged (textfit).
     The script JSON is the source now: never re-merge an old work/tl batch TSV.
     RPG translation complete (2026-11-05): rpg12-rpg16 (the Sages, Religion, Ancia, Unibus, the Five Dark
     Generals, the Absolute, Ahriman, Sasuke's return, shops, the gem dealer). 3964 / 4228 segments done.
     RPG review done (2026-11-05): 15 batches (rpg08, generated stat lines, spot-checked inside rpg07/09);
     fixes applied straight to script/ (work/review/rpg_fixes*.tsv): Heal 3 (D15), Ryusa's voice, the bomb pun,
     the Absolute's 'only just', 0C5C17, shop tease; glossary aligned to the shipped terms (amulet, Master
     Scroll, demon-busting powder, Fighter in menus). Minors in docs/polish.md.
     Mini stories translated (2026-11-11): all 264, so the whole script is done (4228 / 4228). Prose is
     {br24}-lined (textfit wraps mini_prose 224 px x 8). Choice rows inside prose use {x:N} from the JP
     spacing (8 px per full-width space, 8 px digits/kana); the one stray {col20} (0DD6DB) was dropped
     (docs/polish.md). New names in glossary.md (RR-Z people). Mini review done (4 reviewers, 4 Important
     fixes, minors in docs/polish.md). In-game (warp.py m04 on the build): {next} does NOT clear the
     mini box, so textfit turns a mini {p} into {wait}{clear15} (just {clear15} after an authored {wait});
     pages are split at {wait} boundaries (scratch tool minirefit.py logic: write "{wait}{p}").
     Visual QA sweep of the English build (2026-11-11, `warp.py sweep --tag tour_en`, chunks in
     work/qa/chunks, verdicts in work/qa/verdicts; original sheets are work/qa/warp): en01 done. Fixed from it:
     dialogue lines 176 px+ draw a white bar over the frame (box now 175 px); mini segments that continue
     the previous page get {clear15} when carry + lines > 8 (scratch carry.py logic). Border-bar scan:
     pixel (248,y) white while (249,190) is frame = glitch. Open: boot frames still Japanese (file select
     最初から, name-entry kana grid and 削/終: graphics/name-entry work, not yet done).
     Second sweep (tour_en2, 175 px build): en02 60 ok; en03 23 issues. Stale-pointer check (user request:
     "text that calls the Japanese even though there's English", RR's bug): static scans clean, stale.lua
     probe sweep 0 hits in 234 scenes (docs/re/text.md). But modules with their OWN text formats exist:
       All DONE with tools/modtext.py + tools/modtext.json (English at $FF:E000, loads repointed; caps, 8 px
       cells; kanji set $E6:1310 shared by all three): pachinko machine screen ($82:E978, verified in-game),
       mahjong opponent screen ($C3:79E0-7C31, list $C3:7A14, verified in-game), post-game "RR-Z mysteries"
       page ($C7:E8EE + 4 answers via $C4:D056; not reachable by warp, bytes checked). The word-format scan
       (scratch wordscan.py: kana strings of words ending $FFFF) found no other module text.
       - car spec screen: maker names in katakana (トヨタ MR2 GT), labels and 円: not text in any encoding,
         probably part of the car picture graphics -> graphics pass.
       - tune list: prices clipped ("158500 ye"): " yen" dropped after the code-drawn digits (11 price lists;
         RR used a ¥ in front with a code change, D12: possible later). Grey strip past the frame: check vs JP.
       - choice prompts that wrapped past the box: fixed (0EF651, 0E0B5C, 0F41FA, 0DEDFE) + lint rule.
       - s_EF0DE6 (race start): the warp cannot drive races; original falls back to the title, English shows a
         race view. Not a translation issue unless a real play shows it.
     Other en03 items: s_EF0D9E prompt 0EF651 ("Should I go practice at Daisuke's?") wraps so the Yes/No row is a
     4th line; s_EF0DE6 after "Okay, take the starting line." goes to a top-down road view with black squares
     (original returns to the title: maybe a hang, check); race-day rainbow title card, W Chance display, Perfect
     7 "64回" are graphics. White bar on the dialogue frame: still in 14 tour_en2 scenes with the 175 px rule
     (s_EF181C, s_EF29AA..29FC, s_EF7848, s_EF796E, s_EF865E, s_EF8D3E/90/C4, s_EF9A16, s_EFA9EC); textfit now also
     keeps 7 px for the prompt arrow on waiting lines (ARROW_PX) but that did not clear it. The bar = frame tile at
     map row 21-22 col 31 changing 5005 -> 6005 (palette 4 -> 0 + priority; $06BC colour attr 20); the WRAM map
     $7E:2800 (DMA'd by $D0:75B0 to VRAM $7C00) is not written there (tools/lua/vramwatch.lua): find the writer
     of VRAM $7EBF/$7EDF (maybe DMA from another buffer or the {col}/clear routine), then clamp in asm.
     2026-11-11 later: white frame bar FIXED in the engine (asm/vwf.asm vwf_attrcol: the colour-attribute
     writer $D0:7073/7083 coloured columns past the box; 14/14 scenes clean), dialogue back to 178 px. Price
     lists: ¥ after the price (D27). File select in English (tools/filesel.py, block #86 -> $FE:0000, OAM
     records $C8:01A4..; verified in-game). Name entry (G2) still Japanese: the grid is a BG tilemap from layout
     data in bank $84 (font copied to VRAM $2000 by $84:E0C9); ◀ ▶ 削 終 are sprites (records around $C4:E084,
     tiles $1F4.. of another block); the column-major kana list at $C1:0036.. ("あいうえおかきくけこ..." with
     separators) may be the cursor -> code table. Plan: English grid like RR (tools/rr/keyboard.py), DEL/END.
     Name entry DONE (tools/keyboard.py: Latin layout in the cell glyphs of $C2:71E0, which the cursor also
     reads at $C4:DD70; DEL / END in the raw sprite tiles $C3:0200). Fixed-cell module text uses the original
     centred "I" copied into font slot $49 (mkfont FIXED). Third sweep (tour_en3, build from before the file
     select / keyboard work): en04 59/60 ok (ch10 re-checked: fine), en05 issues fixed (Port Polish, centred I);
     remaining graphics there: race-day card (s_EF0F66), car spec maker katakana + 円, W Chance reel, Perfect 7 回.
     Round 3 (tour_en3, 2026-11-11, one session; a second worker on the same repo does the graphics pass and
     its own en04/en05 chunks - coordinate here): r3_00-03 reviewed. Fixed: white frame bar (engine,
     asm vwf_attrcol: colour-attribute columns clamped; 14/14 scenes clean, dialogue back to 178 px, arrow rule
     off), ¥ after the price (D27), car-name {sub58} reserve 56 px (textfit SUB58_CAR), "I-I lost", Buying /
     Selling (highlight width), parlor rules pages, 36 mid-sentence page breaks reworded, polish list done
     (all ticked or waived). Open from round 3:
       - Stealth board minigame (s_EF2CE0/2D58/2D5E/2DBA) is all Japanese: banners 事件発生 / あかざわの番 /
         カード / 逮捕, prompt "Aボタンで止まります", 逮捕しますか?, cards 1歩移動カード / 投げ縄 / 2歩移動カード,
         使う / 捨てる. Not text data in any encoding and no font reads while it shows: its own tile graphics
         and tilemaps -> graphics pass (find the tileset with lzlog.lua / vramfind.py on the scene). Also
         犯人逃走中, そこに犯人はいない, あかざわはお休み中, cards 3歩移動 / 4歩移動 / たれこみ / とりもち /
         ドーピング / ジョークカード (playtest 2026-11-11).
       - More graphics text found by playtests (graphics pass): Look at Car / pits tuning screen buttons
         ボアアップ CPUチューン ポート研磨 エアロチューン 軽量化 トラクションC スーパーEFI, "ノーマル" in PARTS and the
         car name in katakana ("アンフィニ RX-7"); the graffiti on the car in the opening montage picture.
       - Playtests (docs/playtester-brief.md, work/playtest/): real play from a new game reached the dealer,
         a car purchase, Automax (parts + tune), two street races, a Circuit drag race, the Aiko scene and the
         Stealth job dialogue with no freeze or garbage. The warp-made chapter states (chNN.mss) have fresh-game
         flags, so the resets seen from them are not real (same menu paths replayed on the original behave
         the same). s_EF300E / s_EF3CCC / s_EF3EA0 garbage = warp into race entries, not seen in real play.
         Real-play saves: work/playtest/s_newgame2/0127.mss (car, tuned, street races open).
         Story playtest with tools/lua/slowrival.lua (opponent pinned): won the street races, lost the Champ
         title match (as the story), reached chapter 3's arcade job (work/playtest/s_story1/0098.mss); one
         wording fix (0E1877/0E18B5 "a minute ago"). s_story2 continued: arcade shift, the void-title call,
         the whole Class A tournament won, Aiko's cafe, the wharf (resume work/playtest/s_story2/0064.mss).
         Fixed the Aiko pun (0E2094). "Hey, AKI!ウ" was the in-progress page of a state made on the previous
         build (warp on the current build shows "Hey, AKI!" clean). The pits tune screen = graphics item above.
         s_story3-6d (2026-11-12): wharf loss, Daisuke's wet course (won with tools/lua/winrace.lua: op 7A
         always takes the win branch; Daisuke's race is rubber-banded), Nerima Auto refusals, Reiko's arc to
         her office (resume work/playtest/s_story6d/0042.mss). Fixed: wet-course wording, 46 ellipsis runs
         -> "...", Reiko-arc wording; textfit now reflows an overflowing authored line with its neighbours and
         balances 3+ line paragraphs (456 segments re-wrapped); font p/q dropped 2 rows (p read as capital P).
         s_story7: Reiko's office ($05 is set there, so the Stealth board isn't needed), Gan-san agrees,
         the party call, then the Circuit tournament (resume work/playtest/s_story7/0023.mss). 丁目 -> District N.
         s_story8-16 (2026-11-12): wet title, ice (first Ice Practice must be lost: flag $34), tail job,
         Makoto, Super EFI notes, cap, ice title, the study, Kamakura, the sting, the funny car, the title
         match and the ending, all read in real play; wording fixed per report. Staff credits now English
         (tools/credits.py, D28; blocks #102/#103 -> $FE:2000). Ending state: work/playtest/s_story16/0082.mss.
     GRAPHICS PASS (2026-11-12, two workers - claim an item here before starting it):
       Bank $FE map: $FE:0000 filesel, $FE:1000 racecard, $FE:2000-3FFF credits, $FE:4000-7FFF stealth,
       $FE:8000-BFFF tunescreen (665 + 669), $FE:C000-FFFF specscreen (670 + 672-687, ~9.8 KB).
       Text uses $F0-$F4 (~300 KB, 594 KB left): banks $FC-$FD can hold more graphics (lower build.py
       FREE_END is now $3C0000). $FC:0000-7FFF scenepics (reserved; 14 KB used); $FC:8000-BFFF vsmenu, $FC:C000-FFFF vsplates, $FD:0000-3FFF vsrank, $FD:4000-7FFF cardmode, $FD:8000-9FFF mjrules, $FD:A000-DFFF pachinko, $FD:E000-FFFF luminous; bank $FD is full.
       Done: file select, name entry, race-day card, credits, Stealth board (other worker), tune screen
       (tools/tunescreen.py: car-name plates for all 16 cars, the six tune buttons, Super EFI button, part icon
       labels SUPER/HYPER/INTER/NORM/SLICK/RAIN/STUD), car spec screen (tools/specscreen.py: 16 car names
       "TOYOTA CELICA GT-FOUR"..., two Japanese engine lines, 円 -> ¥ in font 670), opening graffiti on the
       hero's car IDIOT / SLOW and Fujiharu's shop sign FUJI / HARU (tools/scenepics.py, a pixel editor for
       scene pictures), VS mode menus (tools/vsmenu.py: mode / players / race / course / points / play again), VS TUNE / PARTS plates (tools/vsplates.py), VS ranking titles, course line and default record name
       KING for チャンプ (4 characters max; tools/vsrank.py), VS Card Mode screen (tools/cardmode.py: tune strips,
       DRY / WET / ICE tags, W / L and RACE N boxes, part icon labels as on the tune screen), mahjong rule
       screen (tools/mjrules.py), W Chance! LCD banner + Perfect 7 counter (tools/pachinko.py), Luminous Road
       LCD texts: prologue, staff roll, defeat (tools/luminous.py; reach the machine with warp.lua
       SCRIPT=0xEF282C CH=4, docs there).
       Final sweep 2026-11-12 (work/qa/final1, 234 scenes, unique frames reviewed): story scenes clean.
       Mahjong DONE except the drawn-hand announcements: result screen (tools/mjresult.py: yaku, limits,
       seats, KO/OYA, FU/HAN/PTS, DORA/URA/RON/SELF, GAME OVER / YAKITORI / UMA strips), call buttons
       (tools/mjcalls.py), panel E1..N4 + DORA (tools/mjpanel.py), rules (tools/mjrules.py). Compass winds
       東南西北 kept (they match the tile faces). Graphics may use banks $F8-$FE now (build.py FREE_END
       $380000; $F8:0000 mjresult, $F8:2000 mjcalls, $F8:4000-7FFF mjpanel; next free $F8:8000).
       Mahjong draw cards DRAW / TENPAI / NOTEN (tools/mjdraw.py), standing banners WIN STREAK / YOU WIN /
       2ND / 3RD / OH NO! + alley notice (tools/mjbanner.py), RPG default party names (tools/rpgnames.py).
       MINIGAMES MODE (2026-11-13): the title's 4th item, shown once SRAM $B0:6AFC is set (story cleared);
       test it with a Lua write of $B0:6AFC = 1 (scratch evmode.lua: emu.write(0xB06AFC, 1) every frame)
       and the route 800 -, start, 200 -, down, a, then the card (cursor 0-5: ARREST, Borderline, FACTORY,
       pachinko, Gambling Demon, mahjong). Done: select cards (tools/mgcards.py), Factory title menu
       2P VS PLAY / 2P 10 ROUNDS (tools/mgmenus.py), mahjong 八連荘 title logo MAHJONG LEGEND / PAARENCHAN /
       EIGHT IN A ROW + menu HANCHAN / FULL GAME / STREAK TRIAL / RANKING (tools/mjlogo.py, mjtitle.py),
       pachinko parlor front LUCKY PARLOR + OPEN stands (tools/pachfront.py; the front waits for an input
       I did not find, original too), and ギャンブルの鬼 = Gambling Demon: its own text engine and script
       (50 scenes, script/gamble/gamble.json, tools/gamble.py: script moved to $CC:A000, engine patched to
       the dialogue font's codes + VWF; docs in the tool), title GAMBLING / DEMON, HUD CASH / GOAL, the
       closing THE END sprite (tools/gamblegfx.py), town / noodle-shop signs (tools/gamblepics.py).
       ARREST and Borderline show no Japanese. Bank use added: $F8:8000 mjdraw, $F8:A000 mjbanner,
       $F8:E000 gamble HUD, $F8:E800 mgmenus, $F8:F000 mjtitle, $F9:0000 / $F9:8000 mjlogo, $F9:C000 gamble
       sprites, $FA:0000 gamble title, $FA:8000 mgcards, $FB:0000 pachfront, $FB:8000 gamblepics, $CC:A000
       gamble script; free: rest of $FB, $FC:0000 scenepics reserve.
       2026-11-13: pachinko card done past its front (the front needs Start mashed; see pf runs: --mash 45
       --mash-key start): title menu LIMIT TRIAL / FREE PLAY / RANKING (sys1 #53 is shared with the mahjong
       title, whose menu is now HALF GAME / FULL GAME / STREAK TRIAL / RANKING; tools/mjtitle.py), the hall's
       machine list + its five lines on their own printer, and the LIMIT TRIAL win glyphs BIG / WIN
       (tools/pachhall.py). Gambling Demon ending seen by forcing scene 38 (Lua: $7E:0706 = 38, $0708 = 0
       once a scene runs): SOBA MIKA, THE END, FAMICOM THEATER all English. Graphics tools take English
       glyphs from mkfont.english_glyphs() (the built ROM only has them after asar).
       Left (not seen in play, built and checked offline): the pachinko card's result screens (string 4 limit
       + BIG / WIN, string 5 game over; $C2:DE89 after the machine, needs a limit or running out of balls);
       #34 tiles 6-11 (small kana on the LUMINOUS plate, not shown in play). Reaching
       a mahjong game: warp.py mahjong_parlor --state-out, then the lineup / rules route in
       tools/mjresult.py's history (A, right, A, right, A, A; 5 x down + A on the rules); auto-play = --mash 20.
       Claimed by this worker (session 9aca4941): car spec screen (maker names, 円), race HUD / FLYING,
       W Chance / Perfect 7, mahjong, result banners, scene signage, VS mode (all menus, ranking, card
       mode: survey work/playtest/g_vs), the rest of docs/re/graphics.md.
       - 8-line mini-story pages put the 8th line on the bottom art (m04, m06, m07, m11, m14): the original's
         pages are 8 lines too (m04 checked), so kept.
     Story pass DONE (2026-11-11, docs/story-reviewer-brief.md, parts work/review/story/main01-09 +
     rpg03-05 in address order): 1 Critical (0E5154 "Miss Akazawa", Reiko's slip) and 2 Important (the
     hero's lost Champ title at 0E04CE/0E076D; the fixer's soft voice 0F19B6-0F1A23) fixed, minors applied
     (work/review/story_minors.md; report wording groper / panty thief / cross-dresser, Dammit, Dad, dry
     course, the RPG clerk polite as the JP).
     Step 3 DONE (2026-11-13): story pass of every part (`tools/storyparts.py` -> work/qa/story/chapters,
     20 parts incl. rpg01/02, mini01-05, gamble; gate `qa_gate.py check work/qa/story/manifest.tsv
     work/qa/story/verdicts` exits 0). One Important (Randy's broken English drifting fluent, 0DCA92 /
     0DC5BF) fixed; all reviewer minors applied or waived (work/review/polish_20261113*.tsv), docs/polish.md
     has no unticked line. Mini visual QA: titles centre on screen x 128 (= {x:N} + width/2 = 64 px), so
     the two wider than 128 px were shortened ("Rakunan Island Story", "I Love You Most of All!!");
     "Operation: Cooking Jitters" (6 px right) and "Hanako in the Back Seat" (3 px) kept. Choice rows
     (stunt Yes/No, FTO 1-4) use the JP pixel columns, FTO row checked in-game (warp m05); the stunt row
     needs a driven run (the car sits at 0 km/h under mash), same columns as the JP.
     Step 4 DONE: `tools/release.py` (see AGENTS.md); test run v0.9_test made a 4 MB patched image,
     BPS verified. Step 5: `warp.py sweep --tag sweep` -> work/qa/sweep, gate manifest work/qa/sweep/manifest.tsv.
     First sweep reviewed (8 chunks, 234 sheets): 222 ok, 12 issues, all fixed (c5ec19b): file-select play
     time drew EMPTY's Y stem as the blank digit (OAM templates $C8:01C4+ use tile $3F; now $4F) and MIN
     sat on the digit (sprite x 219); Tomo-chan's intro page ran over her (0D5717 shortened); Buy a car
     highlight (Buying / Selling like 0E2xxx); "Luminous" in the hall menu; "L and R" break; 0EAC91 one
     page; 0EAD6A "Total so far". Re-sweep work/qa/sweep2 running; first sweep kept in work/qa/sweep_old.
     "{num}0,000 yen" (5 lines) is safe: the {num} prize (0E1D22) is the runner-up / best 4 / best 8 money
     (50 / 25 / 10 万, 0E1C47; the 500万 win has its own line) and the dealer discounts are tens of 万.
     Second sweep (work/qa/sweep, r2_chunk_*): 7 of 8 chunks reviewed, 1 issue (0F486B page split, fixed);
     mahjong caption "UNSTOPPABLE ONCE PER GAME". Caveat found: a leftover battery save
     (tools/mesen/Saves/zero4rrz_en.srm) skipped name entry, so warps landed early and the boot route's
     presses skipped some pages; warp.py now deletes the save before each run. ch00-18 + s_EF3680 re-swept
     clean in work/qa/sweep3 (not yet reviewed). TEST PATCH v0.9_test sent to the user (2026-11-13,
     CRC32 145B0729). For the release gate: one more full sweep without the save + review.
     Sweep 4 (work/qa/sweep4, clean boot, all 234) running on the 16:00 build. r2 chunk 003 flagged the Automax
     shop picture's katakana (entries 547/549): banner コーナー -> SALE, sale sign オフ -> OFF (2d0f0f0;
     scenepics Pic.fresh appends 6 tiles past the old end of the $7E:8000 buffer and rewrites the map) - NOT
     yet built or checked in game: after sweep 4, build, warp s_EF2060, look at the picture, re-sweep that scene.
     DONE: sweep 4 complete (234 ok, all on the no-save path), Automax checked in game (SALE / 40 OFF, picture
     intact), s_EF2060 re-captured on the new build; both now in work/qa/sweep. Final review r3_chunk_000-007
     dispatched (the other 233 sheets differ from the current build only in that one picture).
     Final review: 234 / 234 ok (r3_chunk_000-007; then 0F2B3D / 0F2F3A "wanted beaten", s_EFA4A0 / s_EFA698
     re-captured and passed, r4_chunk). Story gate re-inited for the 6 parts those QA lines touched.
     RELEASE CANDIDATE v1.0 BUILT (2026-11-13, `tools/release.py --version 1.0`, every gate passed):
     release/v1.0/Zero4ChampRRZ_EN_v1.0.zip, patched CRC32 FF805F5B. Sent to the user; NOT published.
     Next: the user's playtest / go-ahead to publish (GitHub release by the user's say-so only); the stunt
     story's Yes/No row is the one screen not seen in play.
     VS mode re-checked on the v1.0 image (2026-11-14, work/qa/vs_v10 + vs_v10c; route = work/playtest/g_vs
     log.tsv inputs, then Start/A/B): players, race select, course select (incl. MIXED), race setup TUNE /
     PARTS plates, 1P race HUD + FLYING, result card, PLAY AGAIN?, MODE SELECT, TOP 5 ranking pages,
     POINTS, Card Mode board (W/L, RACE N, car strips), card tune screens, 2-car split race + WIN, board after
     race 1: all English. Not seen in play: a LOSE / draw banner, the card-mode match winner screen, the
     2-player (not COM) race start, ice / mixed ranking pages. Stealth board: done (the open note in round 3 is stale).
     Pre-publish check 2026-12-16 (workspace rebuilt: asar from source, Mesen from the user's zip; rebuild was
     byte-identical to the shipped v1.0). Reached in game (routes and probes in work/pp, not in git):
     - Stunt Yes/No (0DA296): MINI=7, cycle gears (x+left/up, a+x+down...) from the mini route: false starts
       give the fail branch; route cut at frame 7306 leaves the choice on screen. Correct.
     - Card Mode full match (VS route + start/a/b repeated, 32000 frames): COM wins 3-0, board 0W3L / 3W0L,
       then PLAY AGAIN?; same frames and timing as the JP run. The game has no LOSE or DRAW banner: race
       sprite VRAM holds only WIN and FLYING (both original English art).
     - Pachinko results: balls $7E:0C20 (24-bit), money $7E:1E14 (x100 yen). Held at 99990 -> limit screen
       BIG / WIN + string 4; money 0 + 3 balls -> game over string 5. String 4 now "###: PAYOUT LIMIT /
       REACHED. THANK YOU!" (69fcfd9; was "###...", JP is a PA call to machine 100's player).
     - Unreached message ops (evdis: 104 ops, 73 segments; 0D56xx are the mini titles, seen): label jumps
       reach the tune shop lines (0E4437), not the Fujiwara study investigation (0E8204-0E86D9, behind the
       EFE17A "Ask more?" choices) or the return-from-the-other-world chat (0E77BE-0E787E). Still unseen.
     v1.0 REBUILT 2026-12-16 with 69fcfd9 (patched CRC32 7254BFF5; differs from the earlier v1.0 only in the checksum and the hall strings at $FB:D4AC): user chose to keep the earlier reviews, so built with `release.py --waive-review` (reason in release/v1.0/gate_waiver.txt); every other gate passed. Same evening: lowercase redrawn to one x-height (mkfont XH, advances unchanged) and a FREEZE fixed: RPG default party name 'Natasha' (7 letters) hung the party screen after 'Well, I'm off' on every English build incl. the first v1.0 (rpgnames.py now asserts 6; 'Tasha'). v1.0 rebuilt again, CRC32 6DDADD03; 2026-12-18 KING spacing + Buying/Selling centred -> CRC32 8E9FEF8E; same day save-time row, centred cell glyphs, VS menus -> CRC32 6D04E953; MR2 blurb 0C60F6 bike comparison (user) -> CRC32 6225DDC3; Legacy blurb 0C6529 (world record, nonstop) -> CRC32 6BEE0D1B; Stealth board cards 'N-Step Card' (N歩移動カード, was 'Move N Card') -> CRC32 0C27D6FE (waiver text updated). RetroGameTalk post + 17 showcase shots in work/pp (sent to the user). The RPG entry was never in the English sweep (RPG QA ran on the original ROM): full both-ROM freeze check DONE (qa-records/hangcheck/): 232 scenes, 0 freezes, 0 stale reads; RPG walk and Card Mode match identical to the JP. The QA gate data (work/qa)
     was lost with the old workspace, so release.py's gates need a new sweep + review, or `--test`.
     2026-12-18 menu-centring pass (user asked for every menu as the game shows it; 68 shots sent as
     rrz_menus.zip, made with work/pp/menushot.lua: a warp-sweep script that stops the mash at each {col24}
     choice and shoots it, plus play.py sessions: buy a car from the ch04 dealer warp, then the Map hotspot
     sweep finishes ch04). Fixed: (1) home Save/Load file row 0EEB51 read "hr 0 min 5" - the game draws the
     numbers itself after the label cells; now "0h 5m" (labels at {x:111}/{x:151}; "min" clipped at the
     frame). (2) 8 px cell text: narrow glyphs sat at the cell's left ("ABCDEFGHI J", "kl mnop" on the name
     keyboard): mkfont.CELL = centred copies of i l . , ' - ! in unused kana slots (with vwf_left / vwf_adv,
     so a hero name typed with them prints normally in dialogue - checked: "AIli Akazawa"); keyboard.py and
     modtext.py use mkfont.cell_code. (3) the original "I" sits in cols 3-5 ("RANK ING" in the VS menu):
     mkfont.cell_glyph moves it left one column for vsmenu, tunescreen, mjrules and the FIXED slot. Release
     zip in release/v1.0 predates these: rebuild before posting.
     Same day, VS menus centred on x=128 (tools/vsmenu.py draws text at any pixel x; odd-length headers sit half a
     cell off the grid in even-width boxes; item blocks recentred; PLAY AGAIN's YES/NO now use their own palettes,
     both had YES's). Course select (screen 3) recoloured only cols 10-17 of each name row ($84:EEE1), so "WE"/"IC"
     stayed white: name offsets moved 2 cells left, LDY #8 -> #10. Checked in game (normal + card paths).
     RPG status "Level" digit: right-aligned by the engine on the HP/ATK number column, same as the JP.
     User (2026-12-18): leave it as the original has it.
  1. Phase 2 gaps: scenes entered mid-block show the home background until their own picture op (use
     `--fine` per segment for exact entries); skip or auto-finish minigames on a
     solver path (op 6E: arcade job before Reiko, 0E44A7); RPG warps inside the dungeon and the other world
     (own engine: floors, towns, battles); shops / races / pachinko / mahjong / Stealth / Factory / Borderline
     screens (entries exist as scenes: add routes); VS / card modes; credits. Survey items: confirm each graphics
     row's screen; small-font strings (G6, G15, G16, G20); pin 削 in sys1 #86; map each mini-story to its car.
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
