# Event VM, story state and the debug warp (Zero4 Champ RR-Z, J) - 2026-11-05

## Event VM (verified by trace)
- Runner `$D0:8492`: `PHD`, direct page `$1F00`, loop `LDY $04 / LDA [$00],y / INY INY / TAX / JSR ($84AF,x)`
  until `$06` != 0 (yield; set by multi-frame ops). Called once per frame from the main loop.
- State (direct page `$1F00`): `$00-$02` script pointer (24-bit; the handlers only change the low word, so a
  script stays in its bank), `$04` offset, `$06` yield, `$08` call-stack index, stack `$30+` (pairs: offset, then
  pointer low word; 4 bytes per call), `$0A` event index for op 00, `$0E` multi-frame op state.
- Opcodes are 16-bit even words, table `$D0:84AF` (153 entries, 0000-0130): bank-$D0 stubs that `JSL` into the
  handlers in bank `$E1`. Lengths per opcode: `tools/re/evops.py` (handler scan) -> `tools/re/evops.txt`,
  checked against traces; special cases in `tools/re/evdis.py`.
- Control: `00` call event `$EF:463A[$0A]` (index set by native code: phone, map destination...), `02 w` goto,
  `04` return, `82 w` gosub, `84 a v w` if word [a] == v goto w, `86 a v` [a] += v, `32 a v` [a] = v
  (`32 1F06 v` ends the script's slice), `24 a table` jump table on [a] (the table ends where its lowest target
  begins), `C4 a n t1..tn` jump table with a count, `4E table` jump table (map pointer screen), `44 n entries
  cancel` / `5E ...` choice menus (n & $3FFF entries of x, y, width, target; cancel target or $FFFF), `C8 t n`
  goto-like, `6E a b` starts a race / minigame and resumes after it, `C2` story switch (below).
- Flags: `AC n w` / `AE n w` goto w if story flag n is set / clear (bit table `$E1:56F2`: pointer into bank $B0
  + mask), same with tables `$E1:63EA` (`B4`/`B6`) and `$D1:C91A` (`BE`/`C0`). `B8 w` tests `$82`/`$84` (pad).
- Text: `50 m s` message (m = byte index into the message table `$CF:4A41`, i.e. 3 x id; s = speaker / portrait
  word -> `$06B4`), `80 m` message without speaker (handlers `$E1:3B87`, `$E1:3EEC`; docs/re/text.md).

## Story state
- Scripts: bank `$EF` (main story, 64 KB, full) and bank `$E7` (15 mini stories, table `$D1:F08C`, indexed by
  `$A4`, started at `$D0:F92E`). Main entry `$EF:0000` (started at `$D0:BC62`): `84 1E80 0 -> 0014` (new game)
  else `82 1D44` (a loaded game: redraw the home screen), then `$EF:0014`: `C2` = gosub
  `$EF:002C[$B0:6426]`, then `$B0:6426 += 2` and loop. So **`$B0:6426` = 2 x chapter** (0-18; battery RAM).
- Chapters (script, from `$EF:002C`): 0 opening `0052`, 1 `0344` (first home screen), 2 `03CA`, 3 `0410`,
  4 `0476`, 5 `05E6`, 6 `067E`, 7 `0860`, 8 `08EE`, 9 `0946`, 10 `09E6`, 11 `0A34`, 12 `0A92`, 13 `0B30`,
  14 `0B72`, 15 `0D4E`, 16 `0D58`, 17 `0F20`, 18 `10CC` (the ending: calls `6D6A` win scene, `112C`, `6CA0`).
  Each chapter script calls the home-menu loop (`1882` / `1AF2` / `1C76`...) and switches on the menu choice.
- The story's other state lives in bank `$B0` too (`$B0:6382+` places, `$B0:6416`, `$B0:6588+` bits).

## Debug warp (`tools/debug/`, no ROM patch: works on the original and on any build)
- `warp.lua`: at the first VM fetch of `$EF:0000` writes `$B0:6426 = 2*CH` and `$1E80 = 1`, so the game takes
  the loaded-game path and draws that chapter's home screen. With `SCRIPT`, at the first menu opcode (44/5E/1E)
  it pushes that opcode as the return point and jumps to the label (exactly what op 82 does): the scene runs
  with its own pictures and returns to the home menu. With `MINI`, it replaces the story index loaded at
  `$D0:F93A` (route `tools/routes/ministory.txt`: title -> MINISTORY -> A on the car screen).
- `warp.py`: scene table = 19 chapter homes (`ch00`-`ch18`), 15 mini stories (`m00`-`m14`) and every entry
  label of the main-story scripts (`s_EFxxxx`: gosub / menu / switch targets, from `tools/re/evdis.py`), each
  with the message segment ids it shows. `warp.py 0E4910` warps to the scene showing that segment.
  Friendly names: `tools/debug/names.json`. Chapter of a scene = the lowest chapter whose script reaches it.
- Coverage: the walker reaches 2708 of the 2812 message opcodes in banks $EF/$E7 (96%); 227 entry labels.
  Not reached through scenes: the RPG (own engine, bank $C0-$CE text, Daisanji), menus and item/car tables
  (direct table text), the mini stories' prose (another text path), and ~100 message ops behind unknown opcodes
  (`evdis.py unknown`: 0116, 012E, two bad stops).
- Flag solver (`warp.py SEGID --fine`): `evdis.entry_for` walks the branch graph backwards from the message's
  opcode to the nearest entry label; `evdis.pokes_for` finds the cheapest path entry -> message and returns the
  writes its branches need: story-flag bits (A8/AA set/clear, AC/AE BE/C0 B4/B6 tests: tables `$E1:56F2`,
  `$D1:C91A`, `$E1:63EA` give address in $B0 + mask) and taken `84` compares (word = value). warp.lua applies
  them as masked byte writes with the chapter. Verified: 0E6E7F (Reiko's call -> her office, own background).
  Paths through a race / minigame (op 6E) need that minigame finished (mash) before the text shows (0E44A7).
- Limits: a scene runs with the flags of a fresh game except the solver's writes; other compares (counters,
  money) are avoided, not forced. Scenes in chapter 18 run through the chapter warp.

## Next
- Sweep results (`warp.py sweep`): check every sheet; scenes that crash or show the wrong picture need a better
  entry (the scene's caller) or POKES.
- RPG warps (Daisanji: its own map/battle engine), shops, races, minigames (pachinko, mahjong, Stealth,
  Factory, Borderline), the VS / card modes and the credits.
