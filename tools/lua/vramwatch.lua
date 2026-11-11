-- RR-Z: who writes the dialogue box's right-frame tilemap entries (the white bar)? BG2 map at VRAM word $7C00;
-- rows 21-26, column 31. Every write to $2118/$2119 (CPU or DMA) whose VRAM word address is one of those
-- entries: frame, word, register, value, pc and the DMA source registers ($4302-4304, channel 0) when a DMA runs.
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local want = {}
for r = 21, 26 do want[0x7C00 + r * 32 + 31] = true end
local seen = {}
local function w(addr, value)
  local s = emu.getState()
  local va = s["ppu.vramAddress"]
  local reg = addr & 0xFFFF
  local hit = want[va] or (reg == 0x2119 and want[va - 1]) or (reg == 0x2118 and want[va])
  if want[va] or want[va - 1] then
    local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
    local src = rd(0x4304) << 16 | rd(0x4303) << 8 | rd(0x4302)
    local k = string.format("%d %04X %04X %02X", L.frame, va, reg, value)
    if not seen[k] then
      seen[k] = true
      L.log(string.format("VW f%d va=%04X reg=%04X val=%02X pc=%06X dmasrc=%06X", L.frame, va, reg, value, pc, src))
    end
  end
end
for bank = 0, 0x3F do
  for _, b in ipairs({ bank, bank + 0x80 }) do
    L.on_write(b << 16 | 0x2118, b << 16 | 0x2119, w)
  end
end
