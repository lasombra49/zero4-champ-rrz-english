-- RR-Z: catch text read through a path the build did not repoint. In the English build the old text regions
-- are filled with $FF and never reused outside bank $CC, so any CPU read there means a pointer the build missed
-- (in RR such a miss showed the Japanese item names). Logs "STALE pc addr" once per (pc, region).
-- Regions (tools/inventory.py): $CD:0000-FE5F, $CE:0000-7E9D, $CE:7EAA-F770, $CF:0000-4A41; bank $CC is repacked
-- with the near-table text, so it is not watched. Each range is also watched in its $4x mirror.
local seen = {}
local function hit(addr, value)
  local k = string.format("%06X", L.pc())
  if not seen[k] then
    seen[k] = true
    L.log(string.format("f%d STALE pc %06X addr %06X", L.frame, L.pc(), addr))
  end
end
local R = { {0xCD0000, 0xCDFE5F}, {0xCE0000, 0xCE7E9D}, {0xCE7EAA, 0xCEF770}, {0xCF0000, 0xCF4A40} }
for _, r in ipairs(R) do
  L.on_read(r[1], r[2], hit)
  L.on_read(r[1] - 0x800000, r[2] - 0x800000, hit)
end
