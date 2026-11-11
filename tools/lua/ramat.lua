-- RR-Z: dump WRAM ($7E0000-$7FFFFF) to ram_fNNNN.bin and VRAM/CGRAM/OAM to ppu_fNNNN.* at the frames in AT (comma list), e.g. --var AT=1700,1800.
local want = {}
for f in string.gmatch(AT or "1700,1790,1810", "%d+") do want[tonumber(f)] = true end
L.on_frame(function()
  if want[L.frame] then L.dump_ram(string.format("ram_f%d.bin", L.frame)); L.dump_ppu(string.format("ppu_f%d", L.frame)) end
end)
