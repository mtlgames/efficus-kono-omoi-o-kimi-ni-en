-- Write RAM [DLO, DHI) to DFILE at frame DAT:  --var DLO=0x800C8E28 --var DHI=0x800CA000 --var DAT=955 --var "DFILE='H:/x.bin'"
local mem = PCSX.getMemPtr()
L.on_frame(function(n)
  if n ~= DAT then return end
  local f = io.open(DFILE, "wb")
  for a = DLO % 0x200000, DHI % 0x200000 - 1 do f:write(string.char(mem[a])) end
  f:close()
  L.log("DUMP " .. DFILE)
end)
