Freeze check 2026-12-16 on the v1.0 build (CRC32 6DDADD03): every warp scene (232) run on the English and Japanese ROMs with
vmstale.lua (text VM pointers + reads of emptied old text regions), compared by compare.py.
Result: 0 STALE, 0 freezes. 185 same messages, 46 short (English text is longer, fewer messages in the same frames),
1 DIVERGE (s_EF394A: car name differs, Celica vs FTO, a random pick), 3 English stills = idle home menu where the JP warp resets to the title.
Also run by hand: RPG entry + dungeon walk (both ROMs), Card Mode full match, pachinko limit / game over, stunt Yes/No.
