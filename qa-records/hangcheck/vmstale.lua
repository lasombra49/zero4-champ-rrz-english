do
-- RR-Z: log where the text VM ($D0:6FE5, docs/re/text.md) reads text: each new pointer $0692:$0690 once per run of
-- consecutive frames, with the caller's return address. --script tools/lua/vmlog.lua [--var FROM=frame --var TO=frame]
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local seen = {}
local from, to = FROM or 0, TO or 1e9
L.on_exec(0xD06FE5, 0xD06FE5, function()
  if L.frame < from or L.frame > to then return end
  local p = rd(0x0692) << 16 | rd(0x0691) << 8 | rd(0x0690)
  local sp = emu.getState()["cpu.sp"]
  local ret = rd(sp + 3) << 16 | rd(sp + 2) << 8 | rd(sp + 1)
  local key = string.format("%06X", p)
  if not seen[key] then
    seen[key] = true
    L.log(string.format("VM f%d ptr=%06X ret~%06X", L.frame, p, ret))
  end
end)
end
do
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
end
