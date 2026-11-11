-- RR-Z: who reads the fonts? Logs (frame, pc, addr) once per pc for reads of the 1-byte font ($CF:EF10-$CF:FFFF)
-- and the kanji font ($CF:9000-$CF:EF0F) and their $4F mirror. Finds text drawn outside the text VM.
local seen = {}
local function hit(addr)
  local k = string.format("%06X", L.pc())
  if not seen[k] then
    seen[k] = true
    L.log(string.format("FONT f%d pc %06X addr %06X", L.frame, L.pc(), addr))
  end
end
L.on_read(0xCF9000, 0xCFFFFF, hit)
L.on_read(0x4F9000, 0x4FFFFF, hit)
