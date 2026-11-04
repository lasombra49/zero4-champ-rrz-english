-- Story items (debug build only): give items, mark some active, and open the item screen from the hub.
-- Items are 1-based ids into table 0031C7 (1 Jet Engine, 2 Treatment, ... 21 Tank Battle); owned = bit of
-- $1710 + (id-1)/8, active (circled mark, D13) = same bit of $1718 ($00:9A65 builds the list into $0630).
--   emu.py build/zero4rr_debug.sfc --state-in work/states/hub.mss --script tools/debug/items.lua
--     [--var OWN=0x1FFFFF] [--var ON=0x22] [--var OPEN=0]   (bit n-1 = item n; defaults: all 21 owned, 2 and 6 on)
-- OPEN (default 1) runs event opcode 6C (item screen) then 02 (end) as a nested VM session, through the warp
-- hook of asm/debug.asm, from a native stub written to $7F:F000.
local m = emu.memType.snesMemory
local own, on = OWN or 0x1FFFFF, ON or 0x22
local open = (OPEN == nil) or (OPEN ~= 0)
local at = AT or 30
local stub = {0xA9, 0x20, 0x85, 0x5E, 0xA9, 0xF0, 0x85, 0x5F, 0xA9, 0x7F, 0x85, 0x60, 0x5C, 0x1D, 0x8D, 0x00}
L.on_frame(function(f)
  if f ~= at then return end
  for i = 0, 2 do
    emu.write(0x1710 + i, (own >> (8 * i)) & 0xFF, m)
    emu.write(0x1718 + i, (on >> (8 * i)) & 0xFF, m)
  end
  if open then
    for i, b in ipairs(stub) do emu.write(0x7FF000 + i - 1, b, m) end
    emu.write(0x7FF020, 0x6C, m)
    emu.write(0x7FF021, 0x02, m)
    emu.write(0x7FFFF9, 0x00, m); emu.write(0x7FFFFA, 0xF0, m); emu.write(0x7FFFFB, 0x7F, m)
    emu.write(0x7FFFF8, 1, m)
  end
  L.log(string.format("items at f%d: own %06X on %06X open %s", f, own, on, tostring(open)))
end)
