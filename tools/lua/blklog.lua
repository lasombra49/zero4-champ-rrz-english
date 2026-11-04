-- Log every tile-block decompression ($00:89C1, docs/re/graphics.md): frame, block pointer $39-$3B (CPU and file
-- offset), caller return address from the stack.
--   emu.py ... --script tools/lua/blklog.lua
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
L.on_exec(0x0089C1, 0x0089C1, function()
  local p = rd(0x3B) << 16 | rd(0x3A) << 8 | rd(0x39)
  local s = emu.getState()
  local sp = s["cpu.sp"]
  local ret = rd(sp + 1) | rd(sp + 2) << 8
  L.log(string.format("f%d blk=%06X file=%06X dst=%02X%02X%02X ret=%04X", L.frame, p, L.rom_off(p),
    rd(0xF5), rd(0xF1), rd(0xF0), ret))
end)
