-- Log each distinct PC that reads CPU addresses ADDR..ADDR+LEN-1 (any bank, ROM or RAM), with registers and
-- the bytes at $45-$4D (text engine pointers).   emu.py ... --script tools/lua/readwatch.lua --var ADDR=0x408300 --var LEN=32
local a0, n = ADDR, LEN or 1
local mem = emu.memType.snesMemory
local seen = {}
emu.addMemoryCallback(L.safe(function(addr, value)
  local s = emu.getState()
  local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
  local key = string.format("%06X:%06X", pc, addr)
  if seen[key] then return end
  seen[key] = true
  local zp = {}
  for i = 0x45, 0x4D do zp[#zp + 1] = string.format("%02X", emu.read(i, mem)) end
  L.log(string.format("f%d pc=%06X read %06X=%02X A=%04X X=%04X Y=%04X $45..4D=%s", L.frame, pc, addr, value,
    s["cpu.a"], s["cpu.x"], s["cpu.y"], table.concat(zp, " ")))
end), emu.callbackType.read, a0, a0 + n - 1, emu.cpuType.snes, mem)
