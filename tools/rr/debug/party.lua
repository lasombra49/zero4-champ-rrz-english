-- Security-job RPG: fill the party (debug only). Hooks the job's party init loop $07:83FC, which builds one
-- 0x1C-byte record per slot at $1900 + 0x1C * slot from the character id in $18E7 + slot (FF = empty; ids
-- 0 Akazawa, 1 Akane, 2 Marian, 3 Shoko, 4 Mudo, 5 Silver Ball Pops; level-0 SRAM data gets the defaults).
--   --script tools/debug/party.lua [--var PARTY=0x12345]   (hex digits = ids for slots 1..5, F = empty;
--   default 0x12345 = everyone). The slots are only written when the init runs (warping into the job), so from
--   a saved field state the party stays as it is. With MP=1, every member is kept at 99 MP every frame.
-- The game's own pick (Kowloon Building, flag 0x28: tools/debug/flags.lua) is tools/routes/kowloon_pick.txt.
local m = emu.memType.snesMemory
local party = PARTY or 0x12345
local done = false
emu.addMemoryCallback(L.safe(function()
  for slot = 1, 5 do
    local id = (party >> (4 * (5 - slot))) & 0xF
    emu.write(0x18E7 + slot, id == 0xF and 0xFF or id, m)
  end
  if not done then L.log(string.format("party init at f%d: slots 1-5 = %05X", L.frame, party)) end
  done = true
end), emu.callbackType.exec, 0x0783FC, 0x0783FC, emu.cpuType.snes, m)
if MP then
  L.on_frame(function(f)
    for slot = 0, 5 do
      local r = 0x1900 + 0x1C * slot
      if emu.read(0x18E7 + slot, m) ~= 0xFF and emu.read(r + 0x0A, m) ~= 0 then
        emu.write(r + 0x10, 99, m); emu.write(r + 0x11, 0, m)
        emu.write(r + 0x12, 99, m); emu.write(r + 0x13, 0, m)
      end
    end
  end)
end
