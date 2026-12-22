-- String viewer for Efficus: Kono Omoi o Kimi ni... (SLPS_015.49, PS1).
-- Hooks the dialogue box text task entry at 0x800471B4 (requires emu.py --debugger).
-- When the game opens its real dialogue box (e.g. from morning_walk state 40),
-- replaces task->0x3C (Shift-JIS string pointer) with our buffer at 0x801FD000
-- (safe gap between SCENA max end 0x801FCB10 and stack top 0x801FFF00),
-- so any string renders natively in the game's own dialogue box with full control codes.
--
-- Usage:
--   emu.py ROM --debugger --out work/qa/strview \
--     --script tools/debug/warp.lua --var "SCENE='morning_walk'" \
--     --script tools/debug/string_viewer.lua \
--     --var "STR_LIST='work/qa/strview_list.tsv'" --frames 3000
--
-- Or single string via hex Shift-JIS bytes:
--   --var "TEXT_ID='test01'" --var "TEXT_HEX='82a082a282a481a782a682a8'"
--
-- STR_LIST format: one line per string:  <id><TAB><hex Shift-JIS bytes (null-terminated or auto-padded)>
-- Logs "TEXT <id>" and takes a screenshot "sv_<id>.png" once each string has displayed.

local BUF_ADDR   = 0x801FD000  -- free RAM between SCENA[36] end (0x801FCB10) and stack (0x801FFF00)
local TASK_CUR   = 0x800ABCF4  -- pointer to current executing task struct
local MSG_SPEED  = 0x800ABCDC  -- 3 = instant draw
local HOOK_PC    = 0x800471B4  -- dialogue box text update function

local mem = PCSX.getMemPtr()
local function r32(a)
  local i = a & 0x1FFFFF
  return mem[i] + mem[i+1]*256 + mem[i+2]*65536 + mem[i+3]*16777216
end
local function w32(a, v)
  local i = a & 0x1FFFFF
  mem[i]   = v & 0xFF
  mem[i+1] = (v >> 8) & 0xFF
  mem[i+2] = (v >> 16) & 0xFF
  mem[i+3] = (v >> 24) & 0xFF
end
local function w16(a, v)
  local i = a & 0x1FFFFF
  mem[i]   = v & 0xFF
  mem[i+1] = (v >> 8) & 0xFF
end

local items = {}
if STR_LIST and STR_LIST ~= "" then
  local path = STR_LIST
  if not path:match("^%a:[/\\]") and not path:match("^/") then path = (ROOT or "") .. path end
  local f = assert(io.open(path, "r"), "string_viewer: cannot open " .. path)
  for line in f:lines() do
    line = line:gsub("\r", "")
    if line ~= "" and line:sub(1, 1) ~= "#" then
      local id, hx = line:match("^([^\t]+)\t(%x+)$")
      if id and hx then
        items[#items + 1] = { id = id, hex = hx }
      end
    end
  end
  f:close()
elseif TEXT_HEX and TEXT_HEX ~= "" then
  items[1] = { id = TEXT_ID or "0", hex = TEXT_HEX }
else
  error("string_viewer.lua: set STR_LIST or TEXT_HEX")
end

local idx = 1
local loaded_idx = 0
local shown_frames = 0
local active_task = 0
local finished = false

local function write_hex_to_buf(hx)
  local off = BUF_ADDR & 0x1FFFFF
  local n = 0
  for i = 1, #hx, 2 do
    mem[off + n] = tonumber(hx:sub(i, i + 1), 16)
    n = n + 1
  end
  -- ensure even-aligned 0x0000 terminator
  if (n % 2) == 1 then mem[off + n] = 0; n = n + 1 end
  mem[off + n] = 0
  mem[off + n + 1] = 0
end

local TASK_POOL  = 0x800AC578  -- 255 tasks x 0x90
local orig_x, orig_y = nil, nil
local function load_current(task)
  local it = items[idx]
  write_hex_to_buf(it.hex)
  -- Kill any glyph child tasks spawned by this text task so old text vanishes cleanly
  for i = 0, 254 do
    local t = TASK_POOL + i * 0x90
    if t ~= task and r32(t + 0x38) == task then
      w16(t, 0)
    end
  end
  if orig_x == nil then
    orig_x = r32(task + 0x1C) -- fixed-point 16.16 left margin
    orig_y = r32(task + 0x20) -- fixed-point 16.16 top margin
  end
  w32(task + 0x3C, BUF_ADDR)       -- string pointer
  w32(task + 0x44, orig_x)         -- base_x used by newline (0xF4) handler
  w32(task + 0x24, orig_x)         -- cursor_x = left margin
  w32(task + 0x28, orig_y)         -- cursor_y = top margin
  w16(task + 0x6A, 0)              -- char index = 0
  w16(task + 0x68, 0)              -- wait timer = 0
  w16(task + 0x6C, 0)              -- sub-counter = 0
  w16(task + 0x70, 0)              -- name-insert idx = 0
  w16(task + 0x74, 0)              -- name-insert sub = 0
  w16(task + 0x78, 0)              -- name-insert state = 0
  mem[MSG_SPEED & 0x1FFFFF] = 3    -- instant text
  loaded_idx = idx
  shown_frames = 0
  L.log("TEXT " .. it.id)
end

local seen_tasks = {}
local body_task = 0
local body_task_state = 0
local function r16(a)
  local i = a & 0x1FFFFF
  return mem[i] + mem[i+1]*256
end

-- Must be registered at script load for PCSX-Redux
L.on_exec(HOOK_PC, function()
  if finished then return end
  local task = r32(TASK_CUR)
  if task < 0x80000000 then return end
  if not seen_tasks[task] then
    seen_tasks[task] = true
    local x = r32(task + 0x1C) >> 16
    local y = r32(task + 0x20) >> 16
    L.log(string.format("TEXT_TASK %08X id=%d st=%d x=%d y=%d ptr=%08X",
      task, r16(task), r16(task + 2), x, y, r32(task + 0x3C)))
  end
  -- Speaker nameplate sits above y=160; dialogue body sits at y>=160.
  local y = r32(task + 0x20) >> 16
  if y < 160 then return end
  body_task = task
  if body_task_state == 0 then body_task_state = r16(task + 2) end
  active_task = task
  if loaded_idx ~= idx then
    load_current(task)
  end
end)

local HOLD = HOLD_FRAMES or 24
L.on_frame(function(n)
  if finished or active_task == 0 or loaded_idx ~= idx then return end
  shown_frames = shown_frames + 1
  if shown_frames == HOLD then
    local it = items[idx]
    L.shot("sv_" .. it.id .. ".png")
    L.log("SHOT sv_" .. it.id .. ".png frame " .. n)
    if idx < #items then
      idx = idx + 1
      -- Re-enter the text-draw state and clear cached fn ptr so 0x800471B4 runs again
      w16(body_task + 0x02, body_task_state)
      w16(body_task + 0x32, body_task_state)
      w32(body_task + 0x80, 0)
    else
      finished = true
      L.log("STRVIEW_DONE " .. #items)
      L.stop()
    end
  end
end)
