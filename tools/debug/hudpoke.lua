local m = emu.memType.snesMemory
L.on_frame(function(f)
  if f >= 3100 and f <= 3165 then
    emu.write(0x1784, RANKH or 0x03, m); emu.write(0x1783, RANKL or 0x19, m)
    emu.write(0x1780, MON or 0x12, m); emu.write(0x1781, DAY or 0x25, m)
  end
end)
