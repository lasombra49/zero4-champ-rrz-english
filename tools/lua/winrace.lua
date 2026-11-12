-- RR-Z playtest cheat: every race / minigame result the event script tests counts as a win.
-- Event op 7A a b (handler $E1:3EA5, docs/re/events.md) goes to a when $7E:006A == $0E00 (the result of the
-- last op 6E race / minigame), else to b. This hook sets $006A to $0E00 just before the test, so scripted
-- rubber-band races (chapter 4's Wet Practice vs Daisuke: he always runs 1 km/h above the player) still take
-- the win branch. Races the script forces to a loss without op 7A stay lost.
-- Use: play.py SESSION --rom R --state S --script tools/lua/winrace.lua
local mem = emu.memType.snesMemory
L.on_exec(0xE13EA5, 0xE13EA5, function()
  emu.write(0x7E006A, 0x00, mem); emu.write(0x7E006B, 0x0E, mem)
end)
