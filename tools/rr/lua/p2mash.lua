-- Press P2_KEY (default a) on controller 2 for 6 frames every P2_EVERY frames (default 30), from frame P2_FROM.
-- For VS mode runs where the second car is player 2 (the second controller is plugged in, tools/emu-config).
local key, every, from = P2_KEY or "a", P2_EVERY or 30, P2_FROM or 0
L.on_frame(function(f)
  if f >= from and f % every < 6 then emu.setInput({ [key] = true }, 1) end
end)
