-- Start a scene script at any address (debug build). Writes a scene stub to $7F:FF80 (LDA/STA $61-$63 = group,
-- LDA/STA $5E-$60 = SCRIPT, JML $008D1D) and points the warp request at it.
-- Globals: SCRIPT (24-bit script address, original ROM = translated ROM: scripts are not moved);
--   GROUP (optional 24-bit group table; default: read from the scene's own stub STUB, so it follows relocation).
-- Use: warp.py finale --script tools/debug/entry.lua --var SCRIPT=0x02C113
-- Extra --script args run after warp.lua, so on the request frame this overrides the stub warp.lua wrote.
local m = emu.memType.snesMemory
assert(SCRIPT, "set --var SCRIPT=0x.. (and optionally GROUP=0x..)")
local at = 0x7FFF80
L.on_frame(function(f)
  if f == (AT or 30) then
    local g = GROUP
    if not g then  -- stub starts LDA #lo STA $61 LDA #hi STA $62 LDA #bank STA $63
      g = emu.read(STUB + 1, m) | (emu.read(STUB + 5, m) << 8) | (emu.read(STUB + 9, m) << 16)
    end
    local code = {}
    local function lda_sta(v, zp) for _, b in ipairs({0xA9, v, 0x85, zp}) do code[#code + 1] = b end end
    lda_sta(g & 0xFF, 0x61); lda_sta((g >> 8) & 0xFF, 0x62); lda_sta((g >> 16) & 0xFF, 0x63)
    lda_sta(SCRIPT & 0xFF, 0x5E); lda_sta((SCRIPT >> 8) & 0xFF, 0x5F); lda_sta((SCRIPT >> 16) & 0xFF, 0x60)
    for _, b in ipairs({0x5C, 0x1D, 0x8D, 0x00}) do code[#code + 1] = b end
    for i, b in ipairs(code) do emu.write(at + i - 1, b, m) end
    emu.write(0x7FFFF9, at & 0xFF, m); emu.write(0x7FFFFA, (at >> 8) & 0xFF, m); emu.write(0x7FFFFB, at >> 16, m)
    L.log(string.format("entry: group %06X script %06X via stub %06X", g, SCRIPT, at))
  end
end)
