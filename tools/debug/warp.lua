-- RR-Z scene warp (original or English ROM, no ROM patch; docs/re/events.md).
-- Globals:
--   CH      chapter index 0-18 (story switch $B0:6426 = 2*CH, table $EF:002C). Set at the first opcode fetch of
--           $EF:0000 together with $1E80 = 1 ("loaded game"), so the game redraws the home screen itself.
--   SCRIPT  optional $EF:xxxx label: called like the script's own gosub (op 82) from the first menu opcode
--           (44 / 5E / 1E) after the chapter loads; when it returns, the home menu runs again.
--   MINI    optional mini-story index 0-14 (bank $E7 table $D1:F08C); see warp.py (route through the mode menu).
--   POKES   optional "addr=value,addr=value" bytes written with the chapter (story flags, money...).
local m = emu.memType.snesMemory
local function rd(a) return emu.read(a, m) end
local function rw(a) return rd(a) | rd(a + 1) << 8 end
local function ww(a, v) emu.write(a, v & 0xFF, m); emu.write(a + 1, (v >> 8) & 0xFF, m) end
local ch = CH or 1
local state = 0  -- 0 wait EF0000, 1 wait menu op, 2 done
local MENU = { [0x44] = true, [0x5E] = true, [0x1E] = true }

if MINI then
  -- Mini Story mode (route tools/routes/ministory.txt, then A on the car screen): the runner loads the story
  -- index from $A4 at $D0:F93A (LDA $A4 / ASL / TAX / LDA $D1:F08C,x); replace A after the load.
  L.on_exec(0xD0F93C, 0xD0F93C, function()
    local s = emu.getState()
    s["cpu.a"] = MINI
    emu.setState(s)
    L.log(string.format("f%d warp: mini story %d", L.frame, MINI))
  end)
end

L.on_exec(0xD0849F, 0xD0849F, function()   -- event VM: just before LDY $04 / opcode fetch
  if MINI or state == 2 then return end
  local p = rd(0x1F02) << 16 | rw(0x1F00)
  local y = rw(0x1F04)
  if state == 0 then
    if p == 0xEF0000 and y == 0 then
      ww(0xB06426, ch * 2)
      emu.write(0x1E80, 1, m)
      if POKES then   -- "addr=value[/mask],..." byte writes; with a mask only those bits change
        for a, v, mk in string.gmatch(POKES, "(%w+)=(%w+)/?(%w*)") do
          a, v = tonumber(a), tonumber(v)
          local mask = (mk ~= "" and tonumber(mk)) or 0xFF
          emu.write(a, (rd(a) & ~mask & 0xFF) | (v & mask), m)
        end
      end
      L.log(string.format("f%d warp: chapter %d", L.frame, ch))
      state = SCRIPT and 1 or 2
    end
    return
  end
  local op = rw((p & 0xFF0000) | (((p & 0xFFFF) + y) & 0xFFFF))
  if MENU[op] and (p >> 16) == 0xEF then
    local x = rw(0x1F08)
    ww(0x1F30 + x, y); ww(0x1F32 + x, p & 0xFFFF); ww(0x1F08, x + 4)
    ww(0x1F00, SCRIPT & 0xFFFF); ww(0x1F04, 0)
    L.log(string.format("f%d warp: gosub %06X from %06X+%04X", L.frame, SCRIPT, p, y))
    state = 2
  end
end)
