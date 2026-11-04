-- Hold bytes in RAM every frame from frame FROM (default 1): debug only.
--   --script tools/debug/poke.lua --var A1=0x191B --var V1=1 [--var A2=.. V2=..] ... up to A6/V6
-- RPG status per party slot s (record $1900 + 0x1C * s): see docs/re/debug.md.
local m = emu.memType.snesMemory
local from = FROM or 1
local pairs_ = {{A1, V1}, {A2, V2}, {A3, V3}, {A4, V4}, {A5, V5}, {A6, V6}}
L.on_frame(function(f)
  if f < from then return end
  for _, p in ipairs(pairs_) do
    if p[1] then emu.write(p[1], p[2] or 0, m) end
  end
end)
