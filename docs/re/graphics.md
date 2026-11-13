# Graphics and graphics text (Zero4 Champ RR-Z, J)

Nothing of RR's graphics code carries over byte for byte, but the codecs are relatives of RR's. Two tables hold almost
every graphic; both codecs are decoded and tested (`tests/test_gfx.py`, full roundtrips `tools/lz.py test`,
`tools/gfx2.py test`).

## System 1: table $C5:0000 + LZ ($81:8CDE) — `tools/lz.py`
- Table at file 0x050000: 6-byte entries `src lo hi bank, dst lo hi bank` (dst lo = 00, dst hi = VRAM word >> 8;
  `tools/lz.py` calls the dst bank "flag"), 126 of them. Loader $81:899E uses the same scheme as system 2: dst bank
  $01-$7D = this LZ ($81:8CAA; bank 01-0F VRAM via buffer table $81:8C8C, 10 = $7F, else $7E), bank $00 / $7E / $7F
  = the system-2 codecs (all 15 such entries are tile-codec blocks). `gfx2.sys1_decode()` decodes any entry.
- LZ stream: 16-bit flag words, LSB first; the next word is read right after the 16th bit is used (before that bit's
  payload). 1 = literal; 0 0 bb = short match, length bb + 2, offset byte (back 1-256); 0 1 = long match, word
  lo/hi: distance 8192 - ((hi >> 3) << 8 | lo), length (hi & 7) + 2 or, if 0, a byte n (0 = end, 1 = no-op, else n + 1).
  Entry points $81:8CD6 (to $7E), $81:8CDA (to $7F), $81:8CDE (bank in $05); source pointer [$00], dest ($03).
  Decoded sizes match what Mesen logged (`tools/lua/lzlog.lua`).
- Uploads go WRAM $7F:0000 -> VRAM by DMA at $81:8DBC.

## System 2: table $D4:0000 ($80:F636) — `tools/gfx2.py`
- Table at file 0x140000: 6-byte entries `src lo hi bank, dst lo hi bank`, index = X & 0x7FF; 1413 entries (none
  from 1413 on decodes; 159 of the 1413 are zero). Called from the event VM in bank $E1 (picture opcode reads
  index -> $E1:5AF6 -> JSL $80:F636) and elsewhere.
- Destination bank 0 = VRAM byte address (decoded into a WRAM buffer at $EE:$EC, then uploaded); $7E/$7F = WRAM
  (pictures: tiles at $7F:0000 / 4000 / 8000, maps at $7F:C000 / C020 / C040; palettes to $7E:2000-23FF);
  $01-$7D = the system-1 LZ codec ($80:F945; bank 01-0F VRAM via buffer table $80:F927, 10 = $7F, else $7E).
- Block by first byte b0: $FF stored (u16 length); >= $80 LZSS (u16 op count, 8-op groups under a flag byte, 1 =
  literal, 0 = match lo/hi: distance (lo | (hi & 15) << 8) + 1, length (hi >> 4) + 2 or a byte + 18; the copy is
  MVN, A = length - 1); < $80 tile codec = RR's codec generalized (tile size by b0 & 15: 16 / 32 / 64 bytes; mode
  stream offset in the header; modes zero / mask / mask + row XOR / raw or mask + running XOR). Details in the
  `tools/gfx2.py` docstring. Counts: 679 LZSS, 296 stored, 187 LZ, 92 tile.

## Other sources
- **8x16 font as BG tiles**: the file select / name entry module (bank $84) copies 256 glyphs of the 1-byte font
  ($CF:EF10) into VRAM $2000 as 2bpp tiles by CPU writes ($84:E0C9), before the title menu opens. Its screens are
  tilemaps built from layout tables in bank $84 (around $84:E084: entries of glyph code + x/y). Not text-VM text.
- The text VM draws into a WRAM bitmap $7F:E400 uploaded by DMA ($D0:7588); see `docs/re/text.md`.

## Probes (tools/lua/)
`lzlog.lua` (system-1 decompressions), `dmalog.lua` (DMA from banks $00-$3F and $80-$BF; the skill's probe misses
$80+), `vramwr.lua` (CPU writes to $2118/9), `vmlog.lua` (text VM pointers), `glyphlog.lua` (direct glyph draws).
Static sweep sheets: `tools/re/gfxsheet.py OUT [--system c5|d4] [--fmt snes2|snes4] [--only i,j] [--cols 16]`.

## Survey: tile-drawn Japanese (phase 1; in progress)

Status 2026-11-12 (graphics pass): rows found and translated: G3-G5 + mahjong (tools/mjrules.py, mjresult.py,
mjcalls.py, mjpanel.py; G3's #36 is the result-screen font, #40 / #41 the rule screen, #39 the call buttons, #0 /
#1 the table panel), G6 = Luminous Road's LCD sprite font (tools/luminous.py), G22 = W Chance! LCD sprites
(tools/pachinko.py, with Perfect 7's #27), G17 = VS Card Mode (tools/cardmode.py), G8 = VS ranking (vsrank.py).
G23 (#34 LUMINOUS plate) shows English in play. Not reached by any warp or the story playtests: G7 (#70-73
banners), G10 (#53), G11 (#54), G12 (#51), G13 (#58), G24 (#62); the arcade job is Factory (English) and
Borderline is English. Mahjong #37 (流局 / テンパイ brush lettering) not yet seen in play.

Status: the tour so far covers boot -> title -> file select -> name entry -> opening. Static sweeps read: system 1
(all blocks, 4bpp and 2bpp) and system 2 (every distinct non-palette block, zoom 1; scene pictures are 8bpp and
were only skimmed: check them in tour shots). Every block of both tables is now decoded and was looked at; the
16-64 KB system-2 blocks to $7F:0000 (#16-19, #124-127, #302, #308, #320, #326, #332, #420, #426) are not planar
tiles: linear 8bpp (mode 7) graphics or map data, no text seen. Left for phase 2: confirming each row's screen
(needs the debug tool) and finding the strings drawn with the small fonts (G6, G15, G16, G20), which are tile-index
data a screen's code reads, best found by tracing that screen. Block numbers: "sys1 #n" = `tools/lz.py list` index, "sys2 #n" = `tools/gfx2.py list`.

| # | Element | Source | Screen (seen / guess) | Notes |
|---|---|---|---|---|
| G1 | ファイル1-3, 空き, 時間, 最初から, file prompt + はい/いいえ, sound test (TR ON, MUSIC, SE) | sys1 #86 $C25F40 (2bpp, VRAM word $6000) | File select (seen) | In VRAM on that screen (vramfind, 2bpp). "SELECT FILE", STORY / VS / MINISTORY already English |
| G2 | Name-entry keyboard: kana grid, ◀ ▶ 削 終 | kana: 8x16 font tiles (bank $84 module, layout tables in bank $84); 削 終: sys1 #86 (終 seen in the block; 削 not yet pinned) | Name entry (seen) | The grid is the hero's name input: English needs only A-Z a-z (already in the font) |
| G3 | Mahjong yaku names (国士無双, 純正...), 流局, 設定 | sys1 #36 $C6EEF3, #40 $C33B44 (2bpp) | Mahjong minigame (guess) | |
| G4 | テンパイ (large lettering) | sys1 #37 $C548C4 | Mahjong (guess) | |
| G5 | ポン チー カン ロン ツモ buttons | sys1 #39 $C53F34 | Mahjong (guess) | |
| G6 | Small 2bpp font: digits, kana, kanji (王 国 美 光 町 入 日 城 正 次 中...) | sys1 #30 $C6755E | ? | A font: text drawn from it is a string table to find |
| G7 | 連勝 / 優勝 / 無念 result banners with character art | sys1 #70-#73 $C79DAE $C7A9DE $C7B08E $C7B6AE | Minigame results (guess) | |
| G8 | Race HUD set: 最高速, 連勝, ラップ, ミッション, ドライバー... | sys1 #74 $C24A50 (2bpp) | Race / record screens (guess) | |
| G9 | Tuning / shop labels (スピード, ギア, エンジン, 軽量化...) beside English TUNE / PARTS / km/h | sys1 #105 $C85F5B (4bpp) | Shop / tuning (guess) | |
| G10 | Japanese menu words under PUSH START BUTTON | sys1 #53 $C47130 (2bpp) | A minigame title (guess) | |
| G11 | Labels in scene art (街, 伝説, チャン...) | sys1 #54 $C70000 (4bpp) | ? | |
| G12 | Stylized text strip | sys1 #51 $C45D60 (4bpp) | ? | |
| G13 | Line of Japanese under a corridor scene | sys1 #58 $C73908 | ? | |
| G14 | 2bpp Japanese text sets | sys1 #80 $C82B17, #82 $C82F67, #87 $C26620 | Loaded at boot / title (#80, #82) | |
| G15 | Dense 2bpp kanji set | sys1 #102 $C06BB0 | ? | Possibly a font |
| G16 | Small 8x8 font: symbols, A-Z, a-z, katakana, 前 | sys2 #0 $D49F6C (tile codec, 4bpp, VRAM $3000) | ? (HUD) | A font: its strings are a table to find |
| G17 | Race / VS UI: Japanese labels (対戦...) beside English car names (CELICA, MR2, SUPRA, NSX...) | sys2 #77 $EAB6FF (LZSS, VRAM $0000) | VS mode (guess) | Car-name plates alone (sys2 #653 $EC0000) are English |
| G18 | Shop / tuning UI: katakana label row, English PARTS | sys2 #665 $DFBA27 (LZSS, VRAM $3000) | Shop (guess) | Compare G9 (sys1 #105) |
| G19 | レース開始 banner (stylized) | sys2 #1304 $D70000 (LZSS, to $7F:0000) | Race start (guess) | |
| G20 | Small 2bpp 8x8 font: kana, kanji, A-Z, digits | sys2 #670 $EAE81E (LZSS, VRAM $2000) | ? | A font |
| G22 | Katakana lettering beside a city skyline, "SEE YOU AGAIN" | sys1 #25 $C64E48 (tile codec, to $7F:8000) | Ending? (guess) | |
| G23 | "LUMINOUS" plate with small Japanese | sys1 #34 $C6E46E (tile codec, to $7F:1000) | ? | |
| G24 | Stylized lettering beside character art | sys1 #62 $C7551F (tile codec, VRAM $6000) | ? | |
| G21 | Scene pictures (story backgrounds, 8bpp) | sys2, ~90 blocks to $7E:8000 | Story scenes | Opening shows only English signage (TOYOTA, SUBARU, NISSAN): check the rest in tour shots |
