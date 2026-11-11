-- RR-Z: the pachinko machine screen draws text with its own glyph routines in bank $82 ($82:E7E4 kanji-ish,
-- $82:E817 1-byte font), outside the text VM. Log frame, routine, A (glyph code) and the JSR return address.
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local function hook(name)
  return function()
    local s = emu.getState()
    local sp = s["cpu.sp"]
    local ret = rd(sp + 2) << 8 | rd(sp + 1)
    L.log(string.format("PT f%d %s a=%04X y=%04X ret=%04X", L.frame, name, s["cpu.a"], s["cpu.y"], ret))
  end
end
L.on_exec(0x82E7E4, 0x82E7E4, hook("kj"))
L.on_exec(0x82E817, 0x82E817, hook("b1"))
