-- RR-Z: who writes the dialogue box's right-frame tilemap entries (the white bar)? The text area's map rows are
-- DMA'd from $7F:0200 ($D0:6C96) to VRAM from row 21 ($7EA0); column 31 of rows 21-26 = $7F:023E + 64*k.
-- Logs frame, address, value, pc for each change.
local last = {}
local function w(addr, value)
  if last[addr] ~= value then
    last[addr] = value
    L.log(string.format("TM f%d %06X = %02X pc %06X", L.frame, addr, value, L.pc()))
  end
end
for k = 0, 5 do
  local a = 0x7F023E + 64 * k
  L.on_write(a, a + 1, w)
end
