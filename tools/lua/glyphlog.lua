-- RR-Z: log direct calls to the glyph drawers ($D0:76FA 1-byte font, $D0:7842 kanji; docs/re/text.md): frame,
-- glyph code (A), caller return address. Finds strings drawn outside the text VM (file select, name entry...).
-- --script tools/lua/glyphlog.lua [--var FROM=frame --var TO=frame]
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
local from, to = FROM or 0, TO or 1e9
local last
local function hook(kind)
  return function()
    if L.frame < from or L.frame > to then return end
    local s = emu.getState()
    local sp = s["cpu.sp"]
    local ret = rd(sp + 3) << 16 | rd(sp + 2) << 8 | rd(sp + 1)
    local ret2 = rd(sp + 2) << 8 | rd(sp + 1)
    L.log(string.format("G f%d %s a=%04X x=%04X y=%04X db=%02X ret~%06X/%04X", L.frame, kind, s["cpu.a"], s["cpu.x"],
      s["cpu.y"], s["cpu.dbr"] or 0, ret, ret2))
  end
end
L.on_exec(0xD076FA, 0xD076FA, hook("b1"))
L.on_exec(0xD07842, 0xD07842, hook("kj"))
