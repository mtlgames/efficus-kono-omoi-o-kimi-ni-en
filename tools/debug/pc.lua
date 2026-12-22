-- Every 60 frames: main state, CD state, script base / program counter and the words there, and the overflow area.
local mem = PCSX.getMemPtr()
local function r32(a)
  a = a % 0x200000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
L.on_frame(function(n)
  if n < 960 or n % 60 ~= 0 then return end
  local p = r32(0x800ABD2C)
  local base, pc = r32(p), r32(p + 4)
  L.log(string.format("PC %d state=%d cd=%d base=%08X pc=%08X [%08X %08X] head=%08X over=%08X", n, mem[0xABCD6],
    mem[0xABC52], base, pc, r32(pc), r32(pc + 4), r32(0x801E8000), r32(0x80105800)))
end)
