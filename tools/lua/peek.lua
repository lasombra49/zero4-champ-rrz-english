-- Print LEN bytes at CPU address ADDR on frame AT (default 1).
--   emu.py ... --script tools/lua/peek.lua --var ADDR=0x7F30A8 --var LEN=16 [--var AT=10]
local mem = emu.memType.snesMemory
L.on_frame(function(f)
  if f ~= (AT or 1) then return end
  local t = {}
  for i = 0, (LEN or 16) - 1 do t[#t + 1] = string.format("%02X", emu.read(ADDR + i, mem)) end
  L.log(string.format("f%d %06X: %s", f, ADDR, table.concat(t, " ")))
end)
