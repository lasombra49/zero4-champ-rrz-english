# Text engine and script layout (Zero4 Champ RR-Z, J)

HiROM FastROM, 3 MB, header map $31, cart type $02 (ROM + RAM + battery), 8 KB SRAM, no DSP. Header title
"ｾﾞﾛﾖﾝﾁｬﾝﾌﾟRRZ". File offset of $BB:AAAA = (BB & 0x3F) << 16 | AAAA. RR (LoROM + DSP-1) notes:
github.com/lasombra49/zero4-champ-rr-english docs/re/text.md. Nothing of RR's engine code or font is reused
byte for byte; the encoding is a cousin of RR's (hiragana in the same order, あ = 07 instead of 09).

## Encoding (verified: opening scene decoded, decode -> encode byte-exact; table `tbl/jp.tbl` from `tools/re/mktbl.py`)
- `07`-`FF` = one glyph of the 1-byte font, glyph = byte - 6. Order: hiragana (07-), digits, A-Z (`5C`=8...),
  `86` = full-width space, katakana (`87`-), punctuation (`E1` ・, `E2` 。, `E3` :, `E4`/`E5` 「」, `DC`/`DD` ( ),
  `D8`-`DA` = left/middle/right pieces of one long dash), a-z = `E6`-`FF`.
  `83` is both "-" and the katakana long vowel ー.
- `01`-`06 xx` = kanji, index = code - 0x100 (0x000-0x547 in the font; written {kNNN} until read: tbl/kanji.txt).
- `00 xx` = control code, never with argument bytes (jump table $D0:715E, 26 entries 00-19):
  00 end (or return from a substring) · 01 new line (+16 px, scrolls at y >= $CA) · 02 wait key + clear big box ·
  03 wait key, continue · 04 substring from RAM pointer $58/$5A · 05 +4 px · 06 half line (+8) · 07 wait + clear ·
  08 +6 px · 09 substring at [$B0:647C] (the hero's name; `{hero}:` starts his lines) · 0A wait + clear the
  dialogue box (page end) · 0B clear dialogue box · 0C decimal number $06B6 · 0D no-wait flag · 0E end-of-message
  wait · 0F-13 colour ($06BC = 20/24/28/2C/00) · 14 new line +24 · 15/16 clear (other boxes) · 17 32-bit number ·
  18 signed number · 19 substring from table $CF:4A41 indexed by $58 (names list).
- A message is `... {next}{end}` (00 0A 00 00); messages sit back to back.

## Fonts (verified by render, `tools/re/fontview.py`)
- 1-byte font: $CF:EF10 (file 0x0FEF10), 8x16 1bpp, 16 bytes per glyph (1 byte per row), drawn by $D0:76FA,
  pen +8 px. Already holds A-Z, a-z, digits and . - ? ! / ( ) : - an English set exists, fixed 8 px wide.
- Kanji font: $CF:9000 (file 0x0F9000), 12x12 1bpp packed, 18 bytes per glyph (3 bytes = two 12-bit rows),
  drawn by $D0:7842, pen +12 px. Index 0x49 = 元, 0x13 = 気.
- Both draw into a WRAM bitmap at $7F:E400 (rows $20 bytes apart): a VWF needs only the pen advance changed.

## Text VM ($D0:6FE5)
- Pointer $0690 (addr) / $0692 (bank), offset $0694; pen x $069A (left margin $0696), pen y $069C (top $0698).
- Substring calls save the return pointer in $06A8/$06AA/$06A6 (one level).

## Where messages are: one global table (verified)
- **$CF:4A41** (file 0x0F4A41): 3-byte entries `lo hi bank`, ~4510 of them (to file ~0x0F7F1B; exact end still to
  confirm from the code's maximum index). Read by the event opcode at $E1:3B87 (`LDA [$00],y` = byte index
  into the table, next word -> $06B4 = speaker/portrait; box at x $44, y $A9) and by control code 19.
- Exactly 4510 entries: entry 4510 would point into bank $80 (code). Entries 3508/3509 point at 0xFF padding
  ($CE:F770): unused. 93 entries point into the middle of a longer message (fall-through pages).
- 4226 distinct targets + 2 orphan messages no entry reaches ($CC:97BE, $CC:D378; tools/re/textscan.py) =
  4228 segments in 6 contiguous regions, 207,006 bytes (RR had ~76 KB): `tools/inventory.py`. Other gaps:
  4 bytes at $CC:E71B (kanji fragment) and a debug label 大作イベントメッセージ at $CE:7E9D. 1338 distinct kanji.
- The table also holds menus (セーブ/ロード, 車を買う/売る, yes/no prompts), car names and car descriptions, and
  placeholder entries "だみーメッセージ". A whole-ROM scan found no other text in the script encoding;
  text drawn as graphics is a separate survey (docs/re/graphics.md, to write).
- Opening scene: $CD:F76E onward (file 0x0DF76E). Other story text at $CC:5900 (file 0x0C5900; Sasuke scene).
- Since every pointer is 24-bit, English can be relocated anywhere (3 MB ROM; HiROM can grow to 4 MB).

## Kanji readings (`tbl/kanji.tsv`, 2026-11-04: all 1338 glyphs the script uses)
- Method: `tools/re/kanji_match.py` (template match vs Shinonome 12, public domain, from plan9port's
  font/shinonome via `tools/re/p9font.py`) gives hints only (~40% top-1: the game's 12 px designs differ);
  readings were made by eye on `tools/re/kanji_sheet.py` sheets; then checked by context:
  duplicates resolved with `tools/re/kanji_ctx.py`, and `tools/re/kanji_check.py` tokenizes every reading's
  contexts with kuromoji (IPADIC; clone github.com/takuyaa/kuromoji.js, run via `tools/re/jptok.js`) and flags
  readings beaten by a look-alike. Context fixed 20 visual misreads (王/玉, 東/束, 吉/告, 衡/衛, 遣/遺, 閲/閥...).
- Index 002 (a circled mark, used once, alone) is still {k102}; 000/001 read as ㊚/㊛ (unconfirmed).
- 089 = 系 also in gal speech ("お菓子作り系?"): intended, not a misread.

## VWF spike (2026-11-05, asm/vwf.asm + tools/vwf.py, verified on the marker build)
- The 1-byte glyph drawer `$D0:76FA` ORs the 8x16 glyph into the bitmap at any pixel x (eight shift variants
  picked by x & 7), so a VWF needs only the pen: `$D0:7014` (`LDX $069A / STX $00`, A = code - 6) -> draw x =
  pen - left[code]; `$D0:7031` (`LDA $069A / ADC #8 / STA $069A`) -> pen += advance[code] (code re-read at
  `[$06],y-1`). Kanji keep their own +12 (`$D0:7060`). Code and tables at `$FF:F000`.
- The game's own Latin glyphs measure 6-8 px inked (i/l 1, mostly 5-7): proportional spacing gains about 20%.
  Dialogue box text area is about 176 px (pen from x $44), 3 lines: ~22 fixed chars, ~27 with this font. A
  narrower English font (RR's, D7, designed to match this series' UI) is the likely next step; widths come from
  the font sheet, the hook stays the same.
- English space: no ASCII space glyph; `86` is the full-width space that menus use for alignment (keep it 8 px).
  An English space needs its own code (an unused glyph slot) with a narrow advance.
- Font (tools/mkfont.py, D7 as RR): the game's Latin glyphs cropped in place (left table all 0, advance = ink +
  1, about 5.6 px a character on average), drawn marks in codes the script never uses: space DB (4 px), comma
  55, apostrophe B7, quote C9, hyphen CA, period 82 redrawn as one pixel. tbl/en.tbl = jp.tbl + ASCII.
  `build.py --try ID=text` puts spike lines into the English build.
- Width gate, first measurement (2026-11-05, chapter-4 home, work/qa/en_try): dialogue box text from x 68 to
  about 246 = **176 px per line, 3 lines** (~31 characters); text past it draws over the frame (no clipping).
- Width gate, all box types (2026-11-05): marker build swept through all 234 warp entries with
  `tools/lua/boxlog.lua` (box origin per message) -> `tools/boxes.json` via `tools/boxes.py update` (1480
  segments seen); each box measured with ruler lines (`build.py --try`, digits 7 px, "1" 6 px), limit = text
  origin to the inside of the frame:
  dialogue 68,169: 178 px x 3 · no portrait 12,169: 234 px x 3 · parts shop 72,169: 174 px x 3 · save prompt
  68,185: 178 px x 1 · menu panel 178,10: 70 px x 6 rows (was 68; remeasured 2026-11-05 on the English home menu: interior ends at x 247,
  so 70 px of advance puts the last ink at x 246) · price lists 10,16: 152 px incl. the price column ·
  mini-story prose 16,20: ~224 px · mini-story title 64,80: ~176 px x 1.
  No box clips: text past the frame draws over it, and the 256 px bitmap wraps, so a too-long menu or list line
  reappears at the left edge of the screen.
- Mini-story prose (rechecked 2026-11-05): the Japanese breaks lines itself with {br24} (code 14, +24 px), up to
  8 lines a page; no engine wrap is involved. textfit wraps mini_prose paragraphs to 224 px x 8 and joins the
  lines with {br24}; author with {br} (or {br24}) for forced breaks, {wait}{br} where a sentence waits.
- RPG windows (2026-11-05): the RPG draws with the same text VM. Way in: `warp.py 0C6BA1 --fine` (Sayuri sends
  the hero down; the run ends on the first dungeon floor; state work/states/rpg_b1.mss), then
  tools/routes/rpg_explore.txt (random walk, Y menu, battles) with tools/lua/boxshot.lua on the ORIGINAL ROM
  (log ptr = segment id; `boxes.py rpg` merges work/qa/rpg/*/log.txt). Y opens the status menu, B closes.
  Boxes: field dialogue 10,170 = 236 px x 3 (ruler) · battle bar 16,14 = 228 px x 1 (ruler) · battle
  command / spell 144,14 ~98 px · menu title 192,12 ~52 px · status labels 16,42 / 16,106 ~34 px · status
  values 64,42 / 64,58 ~50 px · item screen header 24,14 (labels at fixed spaces). Defaults (boxes.py): RPG
  segments with {next}/{page} -> field box; RPG-region messages the event VM shows (Daisanji scenes) -> the
  portrait dialogue box; car descriptions -> dealer box 12,169; names and labels unmeasured (None, 814).
  Not measured: item descriptions (Items menu 説明; needs items in the inventory), shops, towns, spell lists.
- **Bank-$CC near table** (found by the survey: enemy names drew as junk in the relocated build): $CC:0000-
  $06D1 holds 873 16-bit pointers that code reads with `LDA $CC:xxxx,x` and draws with the bank fixed to $CC
  ($E1:3098 enemy names -> $58/$5A, then {sub58}). Sub-tables: $0000 battle commands, $0006 spells, $0100
  items (also the main game's item menu), $0300 item descriptions, $0500 enemies, $0600 a padded table, $06B2
  car descriptions. inventory.NEAR / build.put_near: their targets are packed back into bank $CC
  (0C06E7-0CEF86, freed by relocation) and the entries rewritten; verified in battle (enemy name, command).

## Text reached outside the rewritten tables (checked 2026-11-11, after RR's [$04],y item-list bug)
- The English build fills every old text region with $FF, so a missed pointer shows garbage, never Japanese.
- Static (original ROM, scratch scans): no split LDA #lo / #hi / #bank loads into text (RR's pattern), no other
  24-bit or 16-bit pointer table into the text (only coincidental byte runs in graphics data), no Japanese
  string with an {end} outside the 6 regions. The 2 orphans (0C97BE, 0CD378: RPG lines) have no reference.
- Runtime: `tools/lua/stale.lua` logs any CPU read of the old $CD-$CF regions (bank $CC is repacked, so not
  watched): the original ROM trips it at the text VM ($D0:6FF4); the English build gave 0 hits in a story scene
  and in the RPG field/menu route. Full-sweep run: `warp.py sweep --script tools/lua/stale.lua --tag stale_en`.
- Still Japanese by design of the work left: tile-drawn graphics text and the small-font strings (graphics.md
  G1-G24), which are not in the message table at all.

## Next
- Exact table length (code bound), messages reached another way (menus, names, graphics text), event VM.
- Table entries that are not text (decode as "zzzz..." runs): find and exclude at extraction.
