-- Event VM trace: logs every opcode fetch ($00:8D4B) as "VM bbaaaa: op b1 b2 ..." (8 bytes from [$5E]).
-- Globals: LO/HI (optional 24-bit range to log; default everything), MAXN (default 20000 lines).
-- Use with tools/debug/warp.py SCENE --script tools/lua/vmtrace.lua to see which RAM tests pick a scene's branch.
local m = emu.memType.snesMemory
local n, maxn = 0, MAXN or 20000
local lo, hi = LO or 0, HI or 0xFFFFFF
emu.addMemoryCallback(L.safe(function()
  if n >= maxn then return end
  local p = emu.read(0x5E, m) | (emu.read(0x5F, m) << 8) | (emu.read(0x60, m) << 16)
  if p < lo or p > hi then return end
  local b = {}
  for i = 0, 7 do b[#b + 1] = string.format("%02X", emu.read((p & 0xFF0000) | ((p + i) & 0xFFFF), m)) end
  n = n + 1
  L.log(string.format("VM %06X: %s", p, table.concat(b, " ")))
end), emu.callbackType.exec, 0x008D4B, 0x008D4B, emu.cpuType.snes, m)
