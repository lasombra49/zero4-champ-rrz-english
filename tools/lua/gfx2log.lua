-- RR-Z: log every system-2 graphics load (loader $80:F636, X = table index & $7FF; tools/gfx2.py): frame, index.
local seen = {}
local function hook()
  local s = emu.getState()
  local x = s["cpu.x"] & 0x7FF
  local k = L.frame .. ":" .. x
  if not seen[k] then
    seen[k] = true
    L.log(string.format("G2 f%d idx=%d", L.frame, x))
  end
end
L.on_exec(0x80F636, 0x80F636, hook)
L.on_exec(0x00F636, 0x00F636, hook)
