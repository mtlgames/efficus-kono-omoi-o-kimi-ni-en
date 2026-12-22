-- Log every text task as it starts: TXT <frame> x y flags string-address first-bytes. Needs emu.py --debugger.
--   emu.py build/efficus_marker.cue --debugger --out work/qa/x --script tools/debug/textlog.lua ...
-- On a marker build the first bytes are the string's id, so the log says which box each string was drawn in.
local mem = PCSX.getMemPtr()
local function r16(a) a = a & 0x1FFFFF; return mem[a] + mem[a + 1] * 256 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local frame, seen = 0, {}
L.on_frame(function(n) frame = n end)
L.on_exec(0x800471B4, function()
  local t = r32(0x800ABCF4)
  local p = r32(t + 0x3C)
  if r16(t + 0x6A) ~= 0 or seen[t] == p then return end
  seen[t] = p
  local s = {}
  for i = 0, 31 do
    local c = mem[(p + i) & 0x1FFFFF]
    if c == 0 then break end
    s[#s + 1] = (c >= 32 and c < 127) and string.char(c) or string.format("<%02X>", c)
  end
  local par = r32(t + 0x38)
  L.log(string.format("TXT %d x=%d y=%d scale=%X kind=%04X parent=%d %08X %s", frame, r16(t + 0x1E), r16(t + 0x22),
    r32(t + 0x10), r16(t + 0x34), r16(par), p, table.concat(s)))
end)
