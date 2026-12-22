-- Load after warp.lua: whatever picture a scene asks for, the game loads EVENT.FAD[EV] and KBG.FAD[KBG] from the disc.
-- Every entry of the two tables in RAM ({u16 sector, u16 count}) becomes that record's, once, before the warp.
--   --script tools/debug/warp.lua --script tools/debug/picture.lua --var EV=30 --var KBG=19
local mem = PCSX.getMemPtr()

local function fill(at, count, n)
  if not n then return end
  for i = 0, count * 4 - 1 do
    mem[at + i] = mem[at + n * 4 + i % 4]
  end
end

L.on_frame(function(f)
  if f == 5 then
    fill(0xA1CC8, 161, EV)
    fill(0xA2188, 119, KBG)
  end
end)
