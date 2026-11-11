-- RR-Z: who writes the dialogue box's right-frame tilemap entries (the white bar)? The BG2 map is built in WRAM
-- at $7E:2800 (word n = VRAM $7C00+n) and DMA'd by $D0:75B0; rows 21-26, column 31 = $7E:2D7E + 64*k.
-- Logs frame, address, value, pc for each change.
local last = {}
local function w(addr, value)
  if last[addr] ~= value then
    last[addr] = value
    L.log(string.format("TM f%d %06X = %02X pc %06X", L.frame, addr, value, L.pc()))
  end
end
for r = 21, 26 do
  local a = 0x7E2800 + (r * 32 + 31) * 2
  L.on_write(a, a + 1, w)
end
