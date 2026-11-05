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
