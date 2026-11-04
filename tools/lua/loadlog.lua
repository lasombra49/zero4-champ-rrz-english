-- Log each graphics file the load-list routine decompresses ($00:8821): VRAM word ($0625/$0626), WRAM
-- destination (2 * $2E-$2F in $7E/$7F) and source pointer ($39-$3B), with the frame. Shows where a file lands
-- in WRAM and what follows it (to check whether a block may grow).
local m = emu.memType.snesMemory
emu.addMemoryCallback(L.safe(function()
  local w = emu.read(0x2E, m) | (emu.read(0x2F, m) << 8)
  local src = emu.read(0x39, m) | (emu.read(0x3A, m) << 8) | (emu.read(0x3B, m) << 16)
  local vram = emu.read(0x0625, m) | (emu.read(0x0626, m) << 8)
  L.log(string.format("load f%d: VRAM %04X <- %06X, WRAM %06X", L.frame,vram, src, 0x7E0000 + 2 * w))
end), emu.callbackType.exec, 0x008821, 0x008821, emu.cpuType.snes, m)
