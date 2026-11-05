-- Set or clear story flags (debug only). Event opcodes 52/54 `n addr` jump when flag n is set/clear; flag n is
-- bit (n & 7) of $1700 + (n >> 3) ($00:A9EC). Writes once at frame AT (default 1), before warp.lua's request.
--   --script tools/debug/flags.lua --var SET=0x28 [--var SET2=.. SET3 SET4] [--var CLR=0x29 CLR2 ..]
-- Known: 0x28 = Kowloon Building unlocked (security job offers the six-member party pick), 0x29 = its intro seen.
local m = emu.memType.snesMemory
local at = AT or 1
local function bit(n, on)
  local a = 0x1700 + (n >> 3)
  local v = emu.read(a, m)
  local b = 1 << (n & 7)
  emu.write(a, on and (v | b) or (v & ~b & 0xFF), m)
end
L.on_frame(function(f)
  if f == at then
    for _, n in ipairs({SET, SET2, SET3, SET4}) do bit(n, true) end
    for _, n in ipairs({CLR, CLR2, CLR3, CLR4}) do bit(n, false) end
    L.log(string.format("flags at f%d: $1705=%02X", f, emu.read(0x1705, m)))
  end
end)
