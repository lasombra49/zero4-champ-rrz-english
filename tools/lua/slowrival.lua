-- RR-Z playtest cheat: the drag-race opponent never gets moving, so a playtester can win races and push the
-- story on. Pins the opponent's speed ($7E:1242, 8.8 fixed point, high byte = km/h; found 2026-11-11 by ramsearch
-- against the HUD during a race) to 0
-- every frame. Use: play.py SESSION --rom R --state S --script tools/lua/slowrival.lua
local mem = emu.memType.snesMemory
L.on_frame(function()
  emu.write(0x7E1242, 0, mem); emu.write(0x7E1243, 0, mem)
end)
