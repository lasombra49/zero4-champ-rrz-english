-- Log every {c05}/{c06} splice: after the callback returns ($00:DACD, docs/re/text.md), print the message text
-- pointer $45-$47, the substring pointer $48-$4A (CPU and file offset) and the callback $4B-$4D, plus the first
-- substring bytes. Use to find splices that point into moved or translated data.
--   emu.py ... --script tools/lua/c05log.lua
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local function p24(a) return rd(a + 2) << 16 | rd(a + 1) << 8 | rd(a) end
L.on_exec(0x00DACD, 0x00DACD, function()
  local sub = p24(0x48)
  local bytes = {}
  for i = 0, 11 do bytes[#bytes + 1] = string.format("%02X", emu.read(sub + i, mem)) end
  L.log(string.format("f%d text=%06X sub=%06X file=%06X cb=%06X [%s]", L.frame, p24(0x45), sub,
    L.rom_off(sub), p24(0x4B), table.concat(bytes, " ")))
end)
