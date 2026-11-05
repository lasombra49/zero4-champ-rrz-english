-- RR-Z: log every LZ decompression ($81:8CDE, docs/re/graphics.md): source block, destination, packed and unpacked
-- size. --script tools/lua/lzlog.lua
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local function dp(o) return rd(o) | rd(o + 1) << 8 end  -- direct page is 0 in this game's code
local cur
L.on_exec(0x818CDE, 0x818CDE, function()
  local s = emu.getState()
  local sp = s["cpu.sp"]
  -- return address of the JSR/JSL that reached the entry (best effort: top of stack)
  cur = { src = rd(2) << 16 | dp(0), bank = rd(5), dst = dp(3), f = L.frame,
          ret = (rd(sp + 3) << 16 | rd(sp + 2) << 8 | rd(sp + 1)) }
end)
L.on_exec(0x818DBA, 0x818DBA, function()
  if not cur then return end
  local endp = rd(2) << 16 | dp(0)
  L.log(string.format("LZ f%d src=%06X packed=%d dst=%02X:%04X unpacked=%d ret~%06X", cur.f, cur.src,
    endp - cur.src, cur.bank, cur.dst, (dp(3) - cur.dst) & 0xFFFF, cur.ret))
  cur = nil
end)
