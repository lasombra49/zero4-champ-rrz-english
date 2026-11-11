-- RR-Z: who builds the name-entry keyboard tilemap? Logs CPU/DMA writes to $2118/9 at VRAM word $5422 (row 1,
-- column 2 = あ) with pc and the DMA source, once per (frame, pc).
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local seen = {}
local function w(addr, value)
  local s = emu.getState()
  local va = s["ppu.vramAddress"]
  if va == 0x5422 or va == 0x5423 then
    local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
    local k = L.frame .. ":" .. pc
    if not seen[k] then
      seen[k] = true
      local src = rd(0x4304) << 16 | rd(0x4303) << 8 | rd(0x4302)
      L.log(string.format("KB f%d va=%04X reg=%04X val=%02X pc=%06X dma0=%06X", L.frame, va, addr & 0xFFFF, value, pc, src))
    end
  end
end
for bank = 0, 0x3F do
  for _, b in ipairs({ bank, bank + 0x80 }) do
    L.on_write(b << 16 | 0x2118, b << 16 | 0x2119, w)
  end
end
