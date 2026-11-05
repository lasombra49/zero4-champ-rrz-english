-- RR-Z: log every general DMA (writes to $420B in banks $00-$3F AND $80-$BF; the skill's snes_dmalog.lua hooks only
-- $00-$3F and misses code that runs with DB=$80+). --script tools/lua/dmalog.lua [--var FROM= --var TO=]
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local from, to = FROM or 0, TO or 1e9
local function dma(addr, value)
  if L.frame < from or L.frame > to then return end
  for ch = 0, 7 do
    if value & (1 << ch) ~= 0 then
      local b = 0x4300 + ch * 16
      local src = rd(b + 4) << 16 | rd(b + 3) << 8 | rd(b + 2)
      local s = emu.getState()
      L.log(string.format("D f%d pc=%06X ch%d src=%06X n=%04X bbus=21%02X vram=%04X", L.frame,
        (s["cpu.k"] << 16) | s["cpu.pc"], ch, src, rd(b + 6) << 8 | rd(b + 5), rd(b + 1), s["ppu.vramAddress"]))
    end
  end
end
for bank = 0, 0x3F do
  L.on_write(bank << 16 | 0x420B, bank << 16 | 0x420B, dma)
  L.on_write((bank + 0x80) << 16 | 0x420B, (bank + 0x80) << 16 | 0x420B, dma)
end
