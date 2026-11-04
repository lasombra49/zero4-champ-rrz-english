-- Log every message the game opens: at $00:D807 (message start, after table/index set) record table ($3F-$41),
-- message number ($42), the text pointer it resolves to, and the event-script pointer ($5E-$60).
--   emu.py ROM --script tools/lua/msglog.lua ...   -> log.txt lines "MSG f=.. tab=BB:AAAA n=.. txt=BB:AAAA ev=BB:AAAA"
local function rd(a) return emu.read(a, emu.memType.snesMemory) end
local last = ""
L.on_exec(0x00D81A, 0x00D81A, function()
  local tab = rd(0x41) * 65536 + rd(0x40) * 256 + rd(0x3F)
  local n = rd(0x42) & 0x7F
  local ev = rd(0x60) * 65536 + rd(0x5F) * 256 + rd(0x5E)
  local s = string.format("tab=%06X n=%d ev=%06X", tab, n, ev)
  if s ~= last then
    L.log(string.format("MSG f=%d %s", L.frame, s))
    last = s
  end
end)
