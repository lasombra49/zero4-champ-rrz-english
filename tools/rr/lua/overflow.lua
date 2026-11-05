-- In-game width check (VWF builds): log every glyph that ends past its line/field end ($56 cells * 12 px), i.e.
-- text the window clips. One line per distinct text pointer ($45-$47 = the byte after the glyph), with $56 and
-- the pixel end, so tools/overflow.py can name the string.   emu.py ... --script tools/lua/overflow.lua
local m = emu.memType.snesMemory
local seen = {}
emu.addMemoryCallback(L.safe(function()
  if emu.read(0x7FFFF4, m) == 0 then return end          -- padding call, not a glyph
  local px, w = emu.read(0x7FFFF0, m), emu.read(0x7FFFF3, m)
  local f56 = emu.read(0x56, m)
  local last43, c43 = emu.read(0x7FFFF1, m), emu.read(0x43, m)
  if c43 ~= last43 or emu.read(0x44, m) ~= emu.read(0x7FFFF2, m) then px = c43 * 12 end  -- VwfDraw resyncs
  local stop = px + w
  if stop > f56 * 12 then
    local ptr = emu.read(0x45, m) | (emu.read(0x46, m) << 8) | (emu.read(0x47, m) << 16)
    local key = string.format("%06X", ptr)
    if not seen[key] then
      seen[key] = true
      L.log(string.format("OVERFLOW f%d ptr=%06X field=%d px_end=%d line=%d", L.frame, ptr, f56 * 12, stop,
        emu.read(0x44, m)))
    end
  end
end), emu.callbackType.exec, 0x00DC5E, 0x00DC5E, emu.cpuType.snes, m)
