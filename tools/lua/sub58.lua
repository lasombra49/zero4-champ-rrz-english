-- RR-Z: who sets the {sub58} substring pointer ($58/$5A, direct page 0)? Logs "W58 pc value" for each write to
-- $0058-$005B with a new (pc, value) pair (RPG survey: names drawn through {sub58} that bypass the message table).
local m = emu.memType.snesMemory
local seen = {}
L.on_write(0x0058, 0x005B, function(addr, value)
  local k = string.format("W%04X %06X %02X", addr, L.pc(), value)
  if not seen[k] then seen[k] = true; L.log(string.format("f%d %s", L.frame, k)) end
end)
