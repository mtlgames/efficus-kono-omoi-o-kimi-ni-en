-- Is a RAM area free? Fill [JLO, JHI) with 0x5B at frame JAT, then log at the end how many bytes changed.
--   emu.py ... --script tools/debug/junk.lua --var JLO=0x80105800 --var JHI=0x80106400 --var JAT=1050
local mem = PCSX.getMemPtr()
L.on_frame(function(n)
  if n == JAT then
    for a = JLO % 0x200000, JHI % 0x200000 - 1 do mem[a] = 0x5B end
  elseif n > JAT and n % 100 == 0 then
    local c, lo, hi = 0, nil, nil
    for a = JLO % 0x200000, JHI % 0x200000 - 1 do
      if mem[a] ~= 0x5B then c = c + 1; lo = lo or a; hi = a end
    end
    L.log(string.format("JUNK %d changed=%d %X..%X", n, c, lo or 0, hi or 0))
  end
end)
