-- Debug warp for Efficus: Kono Omoi o Kimi ni... (SLPS_015.49, PS1).
-- Built from $SKILL/assets/warp.lua.template.
-- From a cold boot, waits for the title screen to become idle (state 1, active 1, cd idle 0),
-- clears the task pool, writes the scene's RAM parameters, and switches main state 0x800ABCD6.
--
-- Usage:
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='prologue'" --frames 2400 --sheet
-- Optional --var overrides:
--   GOD=1      pin money (0x800ABC4C) to 99,999 yen
--   FAST=1     instant text speed (0x800ABCDC = 3)
--   NOENC=1    (unused; no random encounters in this game)
--   HEROINE=N  override heroine id (0x800ABC22 / 0x800ABC98)
--   SUB=N      override sub-mode (0x800ABC34)
--   MONTH=N    override month byte (0x800ABC47)
--   DAY=N      override day byte (0x800ABC16)
--   LOVE=N     pin every heroine's affection (ONLY=0..9: just this one's); BOOK=1 fills the calendar's first month
--   NAMES='Last/First/Nickname'   the player's names (English build)
--   GRID=5    town map (SUB=2, 3 or 4): put the hero on a new place every 30 frames
--   STATE=N, RECORD='18=30', POKE='800ABC47=0A ...'   see trigger()
--
-- Note: PCSX-Redux Lua bit ops are signed 32-bit; keep masked values small.
-- scene_states.py regen also passes SCENE_FLAG / SCENE_VAL (RAM address and expected byte value)
-- and checks the last "SCENE_OK <scene>" / "SCENE_FAIL <scene>" line in log.txt.

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a & 0x1FFFFF] end
local function poke(a, v) mem[a & 0x1FFFFF] = v & 0xFF end
local function peek16(a)
  local i = a & 0x1FFFFF
  return mem[i] + mem[i + 1] * 256
end
local function poke16(a, v)
  local i = a & 0x1FFFFF
  mem[i] = v & 0xFF
  mem[i + 1] = (v >> 8) & 0xFF
end
local function poke32(a, v)
  local i = a & 0x1FFFFF
  mem[i] = v & 0xFF
  mem[i + 1] = (v >> 8) & 0xFF
  mem[i + 2] = (v >> 16) & 0xFF
  mem[i + 3] = (v >> 24) & 0xFF
end

-- Key RAM addresses (SLPS_015.49)
local MAIN_STATE   = 0x800ABCD6  -- u16: index into state table 0x800A1218 (0..56)
local ACTIVE_FLAG  = 0x800ABCB6  -- u16: 1 when tasks tick
local CD_STATE     = 0x800ABC52  -- u16: 0 idle, 1 reading, 3 done
local FADE_DONE    = 0x800B79D0  -- u16: 0 or 5 when fade complete
local FADE_FLAG    = 0x800ABD5A  -- u8:  transition/fade active flag
local EVENT_WAIT   = 0x800AC500  -- u16: wait flag checked by state 14
local SUB_MODE     = 0x800ABC34  -- u16: sub-mode / FILES offset selector
local HEROINE_EVT  = 0x800ABC22  -- u16: 1-based heroine id (1..10) for st4/st14
local HEROINE_DAY  = 0x800ABC98  -- u16: 0-based heroine id (0..9, 0xff=empty) for st44
local MONTH_ADDR   = 0x800ABC47  -- u8:  month (10=Oct, 11=Nov, 12=Dec)
local DAY_ADDR     = 0x800ABC16  -- u8:  day of month
local MONEY_ADDR   = 0x800ABC4C  -- u32: yen
local MSG_SPEED    = 0x800ABCDC  -- u8:  message speed (3 = instant)
local TASK_POOL    = 0x800AC578  -- 255 tasks x 0x90 = 0x8F70 bytes
local UNLOCK_FLAGS = 0x800ABD44  -- u16: omake/gallery heroine unlock bits

local TARGET = 0 -- set per scene

-- PROJECT 1: Safe point to warp: Genki logo active (state 19, active 1, CD idle, frame ~960)
-- At this point FILES[0] (font) and FILES[12] (UI) are already loaded and the opening FMV has not started!
-- For SCENE='title', we warp to state 5 (title loader) which transitions to state 1.
local SAFE_ADDR, SAFE_VAL = MAIN_STATE, 19
local function is_safe()
  return peek16(MAIN_STATE) == SAFE_VAL and peek16(ACTIVE_FLAG) == 1 and peek16(CD_STATE) == 0
end

-- PROJECT 2: per scene, RAM writes (table of { state = N, sub = .., heroine_evt = .., heroine_day = .., month = .., day = .., extra = { [addr]=val } })
local SCENES = {
  title              = { state = 5 },
  name_entry         = { state = 25 },
  prologue           = { state = 36 },
  morning_walk       = { state = 40 },
  morning_wakeup     = { state = 16 },
  classroom          = { state = 42 },
  bedroom            = { state = 18 },
  pda_menu           = { state = 24 },
  town_map           = { state = 32, sub = 2 },
  school_map         = { state = 34, sub = 0 },
  part_time_job      = { state = 30 },
  end_of_term        = { state = 28 },
  christmas          = { state = 22 },
  evening_apt        = { state = 26 },
  event_shuko        = { state = 14, heroine_evt = 1 },
  event_tomoe        = { state = 14, heroine_evt = 2 },
  daily_shuko        = { state = 44, heroine_day = 0 },
  daily_empty        = { state = 44, heroine_day = 0xFF },
  omake_menu         = { state = 3,  unlock = 0x07FF },
  credits_shuko      = { state = 4,  heroine_evt = 1 },
  clear_save         = { state = 6 },
}

-- PROJECT 3: transition into the written state (clear task pool, reset flags, write MAIN_STATE)
local function trigger(cfg)
  if cfg.stay then return end
  for i = 0, 0x8F6F do mem[(TASK_POOL + i) & 0x1FFFFF] = 0 end
  poke16(ACTIVE_FLAG, 0)
  poke16(CD_STATE, 0)
  poke(FADE_FLAG, 0)
  poke16(FADE_DONE, 5)
  poke16(EVENT_WAIT, 0)
  if cfg.sub ~= nil then poke16(SUB_MODE, cfg.sub) end
  if cfg.heroine_evt ~= nil then poke16(HEROINE_EVT, cfg.heroine_evt) end
  if cfg.heroine_day ~= nil then poke16(HEROINE_DAY, cfg.heroine_day) end
  if cfg.month ~= nil then poke(MONTH_ADDR, cfg.month) end
  if cfg.day ~= nil then poke(DAY_ADDR, cfg.day) end
  if cfg.unlock ~= nil then poke16(UNLOCK_FLAGS, cfg.unlock) end
  -- Explicit --var overrides
  if SUB ~= nil then poke16(SUB_MODE, SUB) end
  if HEROINE ~= nil then
    poke16(HEROINE_EVT, HEROINE)
    poke16(HEROINE_DAY, HEROINE)
  end
  if MONTH ~= nil then poke(MONTH_ADDR, MONTH) end
  if DAY ~= nil then poke(DAY_ADDR, DAY) end
  if cfg.extra then
    for a, v in pairs(cfg.extra) do poke(a, v) end
  end
  if RECORD then -- RECORD='18=30': script archive entry 18 loads record 30
    local a, b = RECORD:match("(%d+)=(%d+)")
    for i = 0, 3 do poke(0x800A20E0 + a * 4 + i, peek(0x800A20E0 + b * 4 + i)) end
  end
  if peek(0x800471F0) == 0x21 then -- English engine (asm/engine.asm): a warp skips name entry, so set the names
    local last, first, full = (NAMES or "Dota/Genki/Genki-kun"):match("(.*)/(.*)/(.*)") -- NAMES='Last/First/Nickname'
    for a, s in pairs({ [0x800AC538] = last, [0x800B5538] = first, [0x800AC510] = full }) do
      for i = 1, #s + 1 do poke(a + i - 1, s:byte(i) or 0) end
    end
  end
  for a, v in (POKE or ""):gmatch("(%x+)=(%x+)") do poke(tonumber(a, 16), tonumber(v, 16)) end -- POKE='800ABC47=0A ..': bytes
  poke16(MAIN_STATE, STATE or cfg.state) -- STATE=N: any main state, with the scene's other settings
end

-- PROJECT 4: opt-in cheats applied every frame
local function cheats()
  if GOD then poke32(MONEY_ADDR, 99999) end
  if FAST then poke(MSG_SPEED, 3) end
  if LOVE then for h = ONLY or 0, ONLY or 9 do poke16(0x800C6448 + 40 * h + 0x26, LOVE) end end -- every heroine's affection
end

local warped = SCENE == nil or SCENE == "" -- no SCENE: only cheats and flag check (--sav-cases)
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local last
local warped_at = 0

L.on_frame(function(n)
  cheats()
  if not warped and is_safe() then
    trigger(SCENES[SCENE])
    warped, warped_at = true, n
    L.log("WARP " .. SCENE .. " frame " .. n)
  end
  if BOOK and warped and n == warped_at + 740 then -- BOOK=1: fill the first calendar month: a date on even cells, event BOOK, BOOK+1 .. on odd ones
    for i = 0, 34 do
      if i % 2 == 0 then poke(0x800AC260 + i, 1 + i / 2 % 9)
      else poke16(0x800AC2D0 + 2 * i, BOOK + (i - 1) / 2 % 13) end
    end
  end
  if GRID and n >= 560 then -- GRID=5: town map: from the first key (tools/screens.py), a new place every 30 frames, 5 to a row
    local k = math.floor((n - 560) / 30)
    poke16(0x800AC596, 160 + 300 * (k % GRID))
    poke16(0x800AC59A, 100 + 200 * math.floor(k / GRID))
  end
  if ENTRY and warped then -- ENTRY=0x98: start the script there instead of at 0
    local p = peek16(0x800ABD2C) + peek16(0x800ABD2E) * 65536
    if p ~= 0 and peek16(p + 2) == 0x801E then
      poke32(0x801E8000, 0x48110000)         -- fade in
      poke32(0x801E8004, 0x3C000000 + ENTRY) -- jump
      poke32(p + 4, 0x801E8000)
      ENTRY = nil
      L.log("ENTRY frame " .. n)
    end
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
