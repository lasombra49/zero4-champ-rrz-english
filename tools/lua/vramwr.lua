-- RR-Z: log the code that writes VRAM by CPU ($2118/$2119, every system bank): one line per (frame, PC) with the
-- VRAM word address and a count. --script tools/lua/vramwr.lua [--var FROM= --var TO=]
local from, to = FROM or 0, TO or 1e9
local cur = {}
local function w(addr, value)
  if L.frame < from or L.frame > to then return end
  local s = emu.getState()
  local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
  local k = L.frame .. ":" .. pc
  if not cur[k] then
    cur[k] = 1
    L.log(string.format("W f%d pc=%06X vram=%04X reg=%04X", L.frame, pc, s["ppu.vramAddress"], addr & 0xFFFF))
  end
end
for bank = 0, 0x3F do
  for _, b in ipairs({ bank, bank + 0x80 }) do
    L.on_write(b << 16 | 0x2118, b << 16 | 0x2119, w)
  end
end
