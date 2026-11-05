-- RR-Z: like boxlog.lua (one "BOX ptr x y" line per new (ptr, x, y) at the text VM's first byte, $D0:6FE5),
-- plus a screenshot 40 frames after each new box origin (x, y) is first seen: "box_X_Y.png" (RPG window survey).
local m = emu.memType.snesMemory
local function rd(a) return emu.read(a, m) end
local function rw(a) return rd(a) | rd(a + 1) << 8 end
local seen, origins, pending = {}, {}, {}
L.on_exec(0xD06FE5, 0xD06FE5, function()
  if rw(0x0694) ~= 0 then return end
  local p = rd(0x0692) << 16 | rw(0x0690)
  local x, y = rw(0x0696), rw(0x0698)
  local k = string.format("BOX %06X %d %d", p, x, y)
  if not seen[k] then seen[k] = true; L.log(string.format("f%d %s", L.frame, k)) end
  local o = x .. "_" .. y
  if not origins[o] then origins[o] = true; pending[#pending + 1] = {L.frame + 40, o} end
end)
L.on_frame(function(n)
  for i = #pending, 1, -1 do
    if n >= pending[i][1] then L.shot("box_" .. pending[i][2]); table.remove(pending, i) end
  end
end)
