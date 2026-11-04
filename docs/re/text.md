# Text engine and script layout (Zero4 Champ RR-Z, J)

HiROM FastROM, 3 MB, header map $31, cart type $02 (ROM + RAM + battery), 8 KB SRAM, no DSP. Header title
"ｾﾞﾛﾖﾝﾁｬﾝﾌﾟRRZ". File offset of $BB:AAAA = (BB & 0x3F) << 16 | AAAA. RR (LoROM + DSP-1) notes:
github.com/lasombra49/zero4-champ-rr-english docs/re/text.md. Nothing of RR's engine code or font is reused
byte for byte; the encoding is a cousin of RR's (hiragana in the same order, あ = 07 instead of 09).

## Encoding (verified: opening scene decoded, decode -> encode byte-exact; table `tbl/jp.tbl` from `tools/re/mktbl.py`)
- `07`-`FF` = one glyph of the 1-byte font, glyph = byte - 6. Order: hiragana (07-), digits, A-Z (`5C`=8...),
  `86` = full-width space, katakana (`87`-), punctuation (`E1` ・, `E2` 。, `E3` :, `E4`/`E5` 「」, `DC`/`DD` ( ),
  `D8`-`DA` = left/middle/right pieces of one long dash), a-z (`E7`-`FF`, z = `100`: not reachable, see below).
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
  Glyph 250 (z) needs byte 0x100: unreachable as 1 byte, so plain "z" needs a code change or a moved glyph.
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
- 4227 distinct targets, all decode cleanly; 306,558 bytes of Japanese (RR had ~76 KB) in banks $CC, $CD, $CE, $CF.
  1338 distinct kanji used.
- Opening scene: $CD:F76E onward (file 0x0DF76E). Other story text at $CC:5900 (file 0x0C5900; Sasuke scene).
- Since every pointer is 24-bit, English can be relocated anywhere (3 MB ROM; HiROM can grow to 4 MB).

## Next
- Exact table length (code bound), messages reached another way (menus, names, graphics text), event VM.
- Kanji reading (tbl/kanji.txt), as in RR (`tools/re/kanji_sheet.py` style labelled sheets).
