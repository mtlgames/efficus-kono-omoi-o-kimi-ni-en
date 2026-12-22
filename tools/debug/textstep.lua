-- Show every text box of the loaded bytecode script through the game's own interpreter, one after the other.
-- Needs emu.py --debugger; load it after warp.lua. tools/tour.py writes the list and reads the shots.
--   STEP_LIST   path of a list, one box per line: <id> <offset of its 0x42 name tag, or -> <offset:words> [<offset:words> ..]
--               (hex offsets into the script; several parts for a choice, whose lines share one box), or <id> - =<string bytes>
--               for a string that isn't in the script
-- The script's own flow is ignored: before each interpreter step the program counter is set to the word wanted next.
-- 0x52 calls (what a heroine calls the player) run as they are. Each finished box waits in the game's own key wait
-- (0x41) for the shot (<id>.png), then gets circle.
local INTERP  = 0x800446F0  -- start of one interpreter step
local SCRIPT  = 0x800ABD2C  -- pointer to the running script: +0 base, +4 program counter, +0xB started, +0xC counter
local BASE    = 0x801E8000
local SCRATCH = 0x801FD000  -- free: between the largest script and the stack
local PAD     = 0x800ABCA0
local SPEED   = 0x800ABCDC
local HOLD    = HOLD_FRAMES or 3
local PLATE   = PLATE_FRAMES or 24  -- the name plate opens first, then its text appears

local mem = PCSX.getMemPtr()
local function r16(a) a = a & 0x1FFFFF; return mem[a] + mem[a + 1] * 256 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local function w8(a, v) mem[a & 0x1FFFFF] = v end
local function w16(a, v) w8(a, v & 0xFF); w8(a + 1, (v >> 8) & 0xFF) end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536)) end

local steps = {}
for line in assert(io.open(STEP_LIST, "r")):lines() do
  local id, tag, rest = line:match("^(%S+) (%S+) (.+)$")
  local s = { id = id, tag = tag ~= "-" and tonumber(tag, 16) or nil, parts = {} }
  for o, n in rest:gmatch("(%x+):(%d+)") do s.parts[#s.parts + 1] = { tonumber(o, 16), tonumber(n) } end
  s.bytes = rest:match("^=(%x+)$")
  if s.bytes then s.parts[1] = { 0x15020, 1 } end -- SCRATCH + 0x20: a 0x43 word for the string behind it
  steps[#steps + 1] = s
end

-- SCRATCH words: fade in; then "wait for a key"; then "drop the choice lines"
local FADE, WAIT, DROP = SCRATCH, SCRATCH + 8, SCRATCH + 16
local cur, part, mode, held, press, frame, moved = 0, 0, nil, 0, false, 0, 0

local function go(s, at) w32(s + 4, at); w8(s + 0xB, 0); w16(s + 0xC, 0); moved = frame end

local function next_step(s)
  cur, part = cur + 1, 0
  for i = 0, 254 do -- the arrow tasks (id 0x3A) outlive a box here and would fill the pool of 255
    local t = 0x800AC578 + i * 0x90
    if r16(t) == 0x3A then w16(t, 0) end
  end
  local st = steps[cur]
  if not st then mode = "end"; L.log("STEPS_DONE " .. #steps); L.stop(); return end
  if st.bytes then
    w32(SCRATCH + 0x20, 0x43015040)
    local at = SCRATCH + 0x40
    for x in st.bytes:gmatch("%x%x") do w8(at, tonumber(x, 16)); at = at + 1 end
    w8(at, 0)
  end
  if st.tag then mode = "tag"; go(s, BASE + st.tag) else mode = "part" end
end

local function next_part(s)
  part = part + 1
  local p = steps[cur].parts[part]
  if p then mode = "text"; go(s, BASE + p[1]); return end
  mode, held, press = "wait", 0, false
  -- 0x47 only queues a choice line; 0x46 draws them all and waits for the pick
  w32(WAIT, mem[(BASE + steps[cur].parts[1][1] + 3) & 0x1FFFFF] == 0x47 and 0x46000000 or 0x41000000)
  go(s, WAIT)
end

L.on_exec(INTERP, function()
  local s = r32(SCRIPT)
  if s < 0x80000000 or mode == "end" then return end
  local pc = r32(s + 4)
  if mode == nil then
    if r32(s) ~= BASE or pc < BASE or pc > SCRATCH then return end
    for i, w in ipairs({ 0x48110000, 0x41000000, 0x41000000, 0x41000000, 0x45000000, 0x41000000 }) do w32(SCRATCH + 4 * i - 4, w) end
    mode = "fade"
    go(s, FADE)
    L.log("STEPS " .. #steps .. " frame " .. frame)
    return
  end
  if mode == "fade" and pc == FADE + 4 then next_step(s) end
  if mode == "tag" then
    if pc == BASE + steps[cur].tag + 4 then mode = "part" elseif r16(s + 0xC) > 1 then w16(s + 0xC, 15) end
  end
  if mode == "part" then next_part(s) end
  if mode == "text" and r32(s + 4) == BASE + steps[cur].parts[part][1] + 4 * steps[cur].parts[part][2] then next_part(s) end
  if mode == "wait" then
    if r32(s + 4) == WAIT + 4 then mode = "drop"; go(s, DROP) elseif press then w16(PAD, r16(PAD) | 0x20) end
  end
  if mode == "drop" and r32(s + 4) == DROP + 4 then next_step(s) end
end)

L.on_frame(function(n)
  frame = n
  w8(SPEED, 3)
  if mode == "wait" and not press then
    local s = r32(SCRIPT)
    if mem[(WAIT + 3) & 0x1FFFFF] == 0x46 and mem[(s + 0xB) & 0x1FFFFF] < 3 then -- choice lines come 15 frames apart
      if mem[(s + 0xA) & 0x1FFFFF] < 13 then w8(s + 0xA, 13) end
      held = HOLD - 9
    end
    held = held + 1
    if held == (steps[cur].tag and PLATE or HOLD) then
      L.shot(steps[cur].id .. ".png")
      press, moved = true, n
    end
  elseif mode and mode ~= "end" and n - moved > 400 then
    L.log(string.format("STUCK %s mode %s pc %08X", steps[cur] and steps[cur].id or "-", mode, r32(r32(SCRIPT) + 4)))
    mode = "end"
    L.stop()
  end
end)
