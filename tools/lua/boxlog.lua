-- RR-Z: log the text box origin for each message the text VM starts (width gate). At $D0:6FE5 with offset
-- $0694 = 0 (the first byte of a message): "BOX ptr x y" with ptr = $0690-$0692 (map it to a segment id with
-- build/segs.json), x = $0696 (left margin), y = $0698 (top). Once per (ptr, x, y).
local m = emu.memType.snesMemory
local function rd(a) return emu.read(a, m) end
local function rw(a) return rd(a) | rd(a + 1) << 8 end
local seen = {}
L.on_exec(0xD06FE5, 0xD06FE5, function()
  if rw(0x0694) ~= 0 then return end
  local p = rd(0x0692) << 16 | rw(0x0690)
  local k = string.format("BOX %06X %d %d", p, rw(0x0696), rw(0x0698))
  if not seen[k] then seen[k] = true; L.log(string.format("f%d %s", L.frame, k)) end
end)
