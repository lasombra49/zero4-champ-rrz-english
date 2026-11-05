-- Scene warp for the DEBUG build (asm/debug.asm). Globals: STUB (24-bit scene stub address, from
-- tools/debug/scenes.json), AT (frame to request it; default 30, i.e. shortly after the hub state loads).
-- The event VM picks the request up at its next opcode fetch and runs the scene as a nested call.
local m = emu.memType.snesMemory
local at = AT or 30
assert(STUB, "set --var STUB=0x01A913 (see tools/debug/scenes.json)")
L.on_frame(function(f)
  if f == at then
    emu.write(0x7FFFF9, STUB & 0xFF, m)
    emu.write(0x7FFFFA, (STUB >> 8) & 0xFF, m)
    emu.write(0x7FFFFB, (STUB >> 16) & 0xFF, m)
    emu.write(0x7FFFF8, 1, m)
    L.log(string.format("warp requested: stub %06X at frame %d", STUB, f))
  end
  if f == at + 2 and emu.read(0x7FFFF8, m) ~= 0 then
    L.log("warp not taken yet (no opcode fetch): the VM is not running here")
  end
end)
