# Text engine and script layout (Zero4 Champ RR-Z, J)

HiROM FastROM, 3 MB, header map $31, cart type $02 (ROM + RAM + battery), 8 KB SRAM, no DSP. Header title
"ｾﾞﾛﾖﾝﾁｬﾝﾌﾟRRZ". RR (LoROM + DSP-1) notes: github.com/lasombra49/zero4-champ-rr-english docs/re/text.md.

## First look (2026-11-04, by comparison with RR)
- No byte match for RR's font glyphs, its renderer ($00:DBC0), char step ($00:DA76) or message open ($00:D83C),
  and no RR-encoded words: code and font were rebuilt (or the font is compressed).
- Dialogue IS in RR's encoding family (relative search, decoded by eye): 1-byte hiragana in RR's order with
  あ = `07` (RR: `09`), i.e. RR code - 2. `00` = line break, `00 00` = page end, `01`-`04 xx` = 2-byte kanji as in
  RR, but kanji numbers differ. Katakana and punctuation do not follow the same -2 shift: map them separately.
- Script found in at least $CC:5900-$CC:5C60 (file 0xC5900+; "さゆりをよろしくたのむ", "このままでは らちがあかん").
  New character さゆり (Sayuri) and someone called "...さん" written in katakana (not mapped yet).
- Scratch decoder used: shift RR's jp.tbl by -2 for 1-byte codes (to be replaced by tbl/jp.tbl).

## Next
- Map katakana / punctuation / digits from more hits; find the font (ROM-read log while a message prints,
  `snes_romreads.lua`); kanji sheet as in RR (`tools/re/kanji_sheet.py`).
- Find the message open / pointer tables (RR: $3F-$41 table pointer, scene group tables, event VM).
