-- Debug warp for The Airs (PS1, SLPS-01916): from a cold boot, wait for Title Screen idle (task 0x800353C0,
-- state 0x800EB62E == 0, fade 0x800DF518 == 0), write the scene's RAM state and trigger the transition cleanly
-- (no --debugger needed).
--
--   emu.py build/airs_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='town_00'" --frames 2600
--   options, each --var NAME=1:
--     GOD   (pin battle/player durability high)
--     NOENC (suppress sky random encounters)
--     FAST  (instant dialogue typing speed, max Air)
--
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" whenever that check flips, and the last line must be SCENE_OK.

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function peek16(a) local i = a % 0x200000; return mem[i] + mem[i + 1] * 256 end
local function poke16(a, v) local i = a % 0x200000; mem[i] = v % 256; mem[i + 1] = math.floor(v / 256) % 256 end
local function peek32(a)
  local i = a % 0x200000
  return mem[i] + mem[i + 1] * 256 + mem[i + 2] * 65536 + mem[i + 3] * 16777216
end
local function poke32(a, v)
  local i = a % 0x200000
  mem[i] = v % 256
  mem[i + 1] = math.floor(v / 256) % 256
  mem[i + 2] = math.floor(v / 65536) % 256
  mem[i + 3] = math.floor(v / 16777216) % 256
end

local function set_flag(fid, on)
  local addr = 0x800E2318 + math.floor(fid / 8)
  local mask = bit.lshift(1, fid % 8)
  if on then poke(addr, bit.bor(peek(addr), mask))
  else poke(addr, bit.band(peek(addr), bit.bnot(mask))) end
end

local function give_rich_state()
  poke32(0x800DF464, 999999) -- Air (money)
  poke(0x800DF470, 99)       -- Fame
  for i = 0, 231 do
    poke16(0x800E1D20 + i * 2, i) -- all 232 items/parts
    poke(0x800E1B10 + i, 5)       -- quantity = 5 (0x80023490 requires non-zero count!)
  end
  for f = 0x80, 0xFF do set_flag(f, true) end         -- all News articles
  for i = 0, 0x7F do poke(0x800E1CA0 + i, 1) end      -- all God Skills
  for m = 0, 2 do
    poke(0x800E21C8 + m * 0x18, 50)
    for s = 0, 6 do poke16(0x800E21CA + m * 0x18 + s * 2, 500) end
  end
end

-- PROJECT 1: Title Screen idle (task 0x800353C0, state 0x0000, fade == 0)
local SAFE_ADDR, SAFE_VAL = 0x800EB62E, 0x00
local function is_safe()
  return peek32(0x800EB620) == 0x800353C0 and peek16(SAFE_ADDR) == SAFE_VAL and peek32(0x800DF518) == 0
end

-- Task table base = 0x800EB530, stride = 0x18:
--   slot 0x0A = 0x800EB620 (Title / Town main task)
--   slot 0x80 = 0x800EC130 (Main Menu task 0x80023F2C; +0x0E=cursor, +0x10=tab 0..4, +0x14=subpage 0..3)
--   slot 0x100 = 0x800ECD30 (Name Entry task 0x800440D4)

-- PROJECT 2: Scene definitions
local SCENES = {
  title            = { kind = "title" },
  title_load       = { kind = "title_menu", cursor = 1 },
  option           = { kind = "title_menu", cursor = 2, move_down = 1 },
  option_keyconfig = { kind = "title_menu", cursor = 2, move_down = 0 },
  museum           = { kind = "museum" },
  name_entry       = { kind = "name_entry" },

  -- Main Menu & all submenus (populated inventory, news, God Skills, Calendar unlocked)
  menu_root        = { kind = "main_menu", tab = nil },
  menu_items       = { kind = "main_menu", tab = 0 },
  menu_news        = { kind = "main_menu", tab = 1, open_entry = 1 },
  menu_calendar       = { kind = "main_menu", tab = 2 },
  menu_calendar_event = { kind = "main_menu", tab = 2, cal_event = true },
  menu_status      = { kind = "main_menu", tab = 3, sub_presses = 0 },
  menu_spec        = { kind = "main_menu", tab = 3, sub_presses = 3 },

  -- Town Facilities, Shops, Ranking, Alarm Clock, Save, Dialogue, World Map
  shop_buy         = { kind = "town_action", town = 1, action = 9, rich = true, enter_shop = true },
  shop_sell        = { kind = "town_action", town = 1, action = 10, rich = true, enter_shop = true },
  shop_tune        = { kind = "town_action", town = 1, action = 11, rich = true, enter_shop = true },
  alarm_clock      = { kind = "town_action", town = 0, action = 7 },
  race_ranking     = { kind = "town_action", town = 1, action = 8, rich = true },
  race_table       = { kind = "town_action", town = 1, action = 8, rich = true, race_table = true },
  save_screen      = { kind = "town_action", town = 0, action = 12 },
  bounty_info      = { kind = "town_action", town = 0, action = 2, rich = true },
  dialogue_choice  = { kind = "town_action", town = 0, action = 99 },
  talk_list        = { kind = "town_action", town = 1, action = 1, rich = true },
  tune_parts       = { kind = "town_action", town = 1, action = 11, rich = true, enter_shop = true },
  dock             = { kind = "town_action", town = 1, rich = true },
  race_results     = { kind = "town_action", town = 5, action = 131, fast = true },
  world_map        = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4 },
  world_map_g24    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 47 },
  world_map_g25    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 48 },
  world_map_g26    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 49 },
  world_map_g27    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 50 },
  world_map_g28    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 51 },
  world_map_g29    = { kind = "town_action", town = 5, action = 104, fast = true, press_after = 4, map_slide = 52 },
  movie_s3         = { kind = "play_movie", screen_cmd = 8 },
  movie_s4         = { kind = "play_movie", screen_cmd = 9 },
  movie_s6_1       = { kind = "town_action", town = 9, action = 111, flags = { 699 }, fast = true, press_after = 1 },
  movie_s6_2       = { kind = "town_action", town = 9, action = 111, flags = { 699 }, fast = true, press_after = 1, skip_s6_1 = true },

  -- Sky Flight (all 7 sky areas) + Battle + Ending/Credits
  sky_0            = { kind = "sky", sky = 0 },
  sky_1            = { kind = "sky", sky = 1 },
  sky_2            = { kind = "sky", sky = 2 },
  sky_3            = { kind = "sky", sky = 3 },
  sky_4            = { kind = "sky", sky = 4 },
  sky_5            = { kind = "sky", sky = 5 },
  sky_6            = { kind = "sky", sky = 6 },
  battle_normal    = { kind = "battle", sky = 0, enemy = 1 },
  ending_credits   = { kind = "town_action", town = 9, action = 111, flags = { 699 }, fast = true, press_after = 1 },
}
for t = 0, 15 do
  SCENES[string.format("town_%02d", t)] = { kind = "town_map", town = t }
end

local function start_town_warp(town, rich, flags)
  poke(0x800E00C1, 0xFF)
  poke16(0x800DF588, town)
  poke16(0x800DF534, town)
  set_flag(0x144, town == 15)
  set_flag(0x2C4, town == 14)
  if rich then give_rich_state() end
  if flags then for _, fid in ipairs(flags) do set_flag(fid, true) end end
  if town == 0 then set_flag(0x144, false); set_flag(0x2C4, false) end
  poke16(0x800EB62E, 0x50)
end

-- PROJECT 4: Opt-in cheats, applied every frame
local function cheats()
  if FAST then
    poke(0x800E25AC, 0) -- instant dialogue speed
    poke32(0x800DF464, 999999)
  end
  if GOD then
    if peek32(0x800DF390) == 0xFF then
      for i = 0, 2 do
        local base = 0x800E379C + i * 0x38
        local maxhp = peek16(base + 0x0E)
        if maxhp > 0 and peek16(base + 0x10) < maxhp then
          poke16(base + 0x10, maxhp)
        end
      end
    end
  end
  if NOENC then
    if peek32(0x800DF390) == 0xFF and peek32(0x800DF398) == 0 then
      poke32(0x800DF560, 0)
    end
  end
end

local warped = SCENE == nil or SCENE == "" -- no SCENE: only cheats and SCENE_FLAG check (--sav-cases)
local spec = not warped and SCENES[SCENE] or nil
if not warped and not spec then error("warp.lua: no scene " .. tostring(SCENE)) end

local step = 0
local t0 = 0
local cooldown = 0
local last_ok = nil

local function dlg_waiting()
  local wf = peek(0x800E25AF)
  return wf == 0xFF or wf == 0x80 or wf == 0x40
end

local function dock_ready()
  return peek32(0x800EB620) == 0x800201D4 and peek16(0x800DF590) == 11
     and peek(0x800E00C1) == 0 and peek32(0x800DF518) == 0 and peek32(0x800DF500) == 0
end

local function skip_arrival_dlg(abort_script)
  if peek32(0x800DF500) ~= 0 then
    poke(0x800E25AC, 0)
    if abort_script then
      -- Execute the game's own ｜０５ (End Script) cleanly so arrival cutscenes don't stall or force takeoff
      local buf = 0x80171800
      local end_op = { 0x81, 0x62, 0x82, 0x4F, 0x82, 0x54 }
      for i = 1, #end_op do poke(buf + i - 1, end_op[i]) end
      poke32(0x800DF500, buf)
      poke(0x800E25AF, 0)
      poke(0x800E25AE, 1)
      return true
    end
    if dlg_waiting() and cooldown == 0 and L.route_done() then
      L.press("circle", 5)
      L.press("-", 8)
      cooldown = 14
    end
    return true
  end
  return false
end

local function sky_setup(sky_idx)
  -- 0x8002CA6C maps 0x800DF62C + flag 0x1BC -> sky 0..6
  if sky_idx == 0 then poke16(0x800DF62C, 0x40); set_flag(0x1BC, false)
  elseif sky_idx == 1 then poke16(0x800DF62C, 0x40); set_flag(0x1BC, true)
  elseif sky_idx == 2 then poke16(0x800DF62C, 0)
  elseif sky_idx == 3 then poke16(0x800DF62C, 1)
  elseif sky_idx == 4 then poke16(0x800DF62C, 2)
  elseif sky_idx == 5 then poke16(0x800DF62C, 3)
  else poke16(0x800DF62C, 4) end
end

L.on_frame(function(n)
  cheats()
  if cooldown > 0 then cooldown = cooldown - 1 end

  -- PROJECT 3: Trigger scene transition once Title Screen is idle
  if not warped and is_safe() then
    if PRESET_MODEL then set_flag(0x394, true) end
    if TEST_NAMES then poke32(0x8001135C, 0x800AF3C8) end
    warped = true
    t0 = n
    L.log("WARP " .. SCENE .. " frame " .. n)
    if spec.kind == "title" then
      step = 99
    elseif spec.kind == "title_menu" then
      poke(0x800EB632, spec.cursor)
      L.press("circle", 6)
      L.press("-", 30)
      step = 1
    elseif spec.kind == "museum" then
      poke(0x800E00C1, 0xFF)
      for f = 0xC1C, 0xC66 do set_flag(f, true) end
      poke16(0x800EC134, 0)
      poke16(0x800EB62E, 0x40)
      step = 99
    elseif spec.kind == "name_entry" then
      poke(0x800E00C1, 0x00)
      poke16(0x800DF588, 0)
      poke16(0x800DF534, 0)
      set_flag(0x144, false); set_flag(0x2C4, false)
      poke16(0x800EB62E, 0x50)
      step = 1
    elseif spec.kind == "town_map" then
      start_town_warp(spec.town, false, nil)
      step = 1
    elseif spec.kind == "town_action" or spec.kind == "map_slide" or spec.kind == "play_movie" then
      start_town_warp(spec.town or 0, spec.rich, spec.flags)
      step = 1
    elseif spec.kind == "main_menu" then
      start_town_warp(0, true, nil)
      step = 1
    elseif spec.kind == "sky" or spec.kind == "battle" then
      start_town_warp(0, true, nil)
      sky_setup(spec.sky)
      step = 1
    end
  elseif warped and spec and step < 99 then
    if spec.kind == "title_menu" and step == 1 then
      if spec.cursor == 2 and peek16(0x800EB62E) == 7 and peek32(0x800DF518) == 0 and L.route_done() then
        for _ = 1, (spec.move_down or 0) do
          L.press("down", 6)
          L.press("-", 15)
        end
        step = 99
      elseif spec.cursor == 1 and peek16(0x800EB62E) == 0x40 then
        step = 99
      end
    elseif spec.kind == "name_entry" then
      poke(0x800E25AC, 0)
      if peek(0x800ECD30) == 0xD4 then
        step = 99
      elseif dlg_waiting() and cooldown == 0 and L.route_done() then
        L.press("circle", 5)
        L.press("-", 8)
        cooldown = 14
      end
    elseif spec.kind == "town_map" and step == 1 then
      if not skip_arrival_dlg(true) and dock_ready() and L.route_done() then
        poke16(0x80170C02, 4) -- action 4 = Exit Dock onto Town Map (works for all 16 towns!)
        L.press("circle", 6)
        L.press("-", 30)
        step = 99
      end
    elseif spec.kind == "map_slide" then
      poke(0x800E25AC, 0)
      if step == 1 and not skip_arrival_dlg(true) and dock_ready() and L.route_done() then
        -- Inject [cmd:99][portrait:10XX] (0x8162 8258 8258 814F 8250 824F d1 d2) + space + [page] + [end]
        -- via the real dialogue interpreter (0x8001B150 -> 0x80033FD8(slide))
        local pnum = 1010 + spec.slide -- 47..52 -> 1057..1062
        local d1 = math.floor((pnum % 100) / 10)
        local d2 = pnum % 10
        local buf = 0x80171800
        local ops = {
          0x81, 0x62, 0x82, 0x58, 0x82, 0x58, -- ｜９９
          0x81, 0x4F, 0x82, 0x50, 0x82, 0x4F, 0x82, 0x4F + d1, 0x82, 0x4F + d2, -- ＾１０XX
          0x81, 0x62, 0x82, 0x53, 0x82, 0x4F, -- ｜４０ (switch to 2D BG layer)
          0x81, 0x62, 0x82, 0x53, 0x82, 0x50, -- ｜４１ (fade in 2D BG)
          0x81, 0x40, 0x81, 0x97, 0x83, 0xC3, -- space, ＠, ε
        }
        w16 = poke16
        poke16(0x80170C02, 2)
        L.press("circle", 6); L.press("-", 10)
        step = 2; t0 = n
        spec._ops = ops
      elseif step == 2 and peek32(0x800DF500) ~= 0 then
        local buf = 0x80171800
        for i = 1, #spec._ops do poke(buf + i - 1, spec._ops[i]) end
        poke32(0x800DF500, buf)
        step = 99
      end
    elseif spec.kind == "play_movie" then
      poke(0x800E25AC, 0)
      if step == 1 and not skip_arrival_dlg(true) and dock_ready() and L.route_done() then
        -- Inject ￠N (0x81 0x91 0x82 (0x4F+N)) + ε to invoke 0x80016C1C -> 0x80034AA0(movie)
        spec._ops = { 0x81, 0x91, 0x82, 0x4F + spec.screen_cmd, 0x83, 0xC3 }
        poke16(0x80170C02, 2)
        L.press("circle", 6); L.press("-", 10)
        step = 2
      elseif step == 2 and peek32(0x800DF500) ~= 0 then
        local buf = 0x80171800
        for i = 1, #spec._ops do poke(buf + i - 1, spec._ops[i]) end
        poke32(0x800DF500, buf)
        step = 99
      end
    elseif spec.kind == "town_action" then
      if spec.fast then poke(0x800E25AC, 0) end
      if step == 1 then
        if not skip_arrival_dlg() and dock_ready() and L.route_done() then
          if not spec.action then step = 99; return end
          if SCENE=="tune_parts" then poke16(0x800DF590,1) end
          if spec.race_table then
            poke32(0x800DF568, 0x10000) -- > 0xFEFF triggers 0x80021A54 Cannonball Race Results!
            poke16(0x800DF62C, 4)       -- all 5 checkpoints completed
            -- Populate realistic split times (frames/ticks) and ranks in 0x800E3CE8.. so table renders full rows
            for cp = 0, 4 do
              poke32(0x800E3CE8 + cp * 8, 1200 + cp * 900)
              poke16(0x800E3CEC + cp * 8, cp + 1)
            end
          end
          poke16(0x80170C02, spec.action)
          L.press("circle", 6)
          L.press("-", 20)
          step = 2
          t0 = n
        end
      elseif step == 2 then
        if spec.map_slide and peek32(0x800DF500) ~= 0 and not spec._patched_map then
          -- Patch ＾１０５８ inside town05:104 at 0x80171800 to ＾１０XX (1010 + map_slide)
          local pnum = 1010 + spec.map_slide
          local d1 = math.floor((pnum % 100) / 10)
          local d2 = pnum % 10
          for off = 0, 64, 2 do
            local a = 0x80171800 + off
            if peek(a) == 0x81 and peek(a + 1) == 0x4F and peek(a + 2) == 0x82 and peek(a + 3) == 0x50
               and peek(a + 4) == 0x82 and peek(a + 5) == 0x4F and peek(a + 6) == 0x82 and peek(a + 7) == 0x54
               and peek(a + 8) == 0x82 and peek(a + 9) == 0x57 then
              poke(a + 7, 0x4F + d1)
              poke(a + 9, 0x4F + d2)
              spec._patched_map = true
              break
            end
          end
        end
        if spec.enter_shop then
          if peek32(0x800DF480) == 0x80 and peek32(0x800DF518) == 0 and n >= t0 + 45 and L.route_done() then
            L.press("circle", 6) -- enter first category (Front Parts) in Buy/Sell/Tune
            L.press("-", 25)
            step = 99
          end
        elseif spec.press_after and spec.press_after > 0 then
          if dlg_waiting() and cooldown == 0 and L.route_done() then
            L.press("circle", 6)
            L.press("-", 15)
            cooldown = 22
            spec.press_after = spec.press_after - 1
            if spec.press_after == 0 then
              if spec.skip_s6_1 then step = 3; t0 = n else step = 99 end
            end
          end
        else
          step = 99
        end
      elseif step == 3 and spec.skip_s6_1 then
        -- Wait until S6_1 movie starts (0x800DF3A4 == 0xFF and 0x800E2078 == 3), then press Start to advance to S6_2
        if peek(0x800DF3A4) == 0xFF and peek16(0x800E2078) == 3 and n >= t0 + 180 and L.route_done() then
          L.press("start", 8)
          L.press("-", 30)
          step = 99
        end
      end
    elseif spec.kind == "main_menu" then
      if step == 1 and not skip_arrival_dlg() and dock_ready() and L.route_done() then
        set_flag(0x144, true) -- unlock Calendar tab in Main Menu
        if spec.cal_event then
          set_flag(4, true)
          poke(0x800DF411, 1) -- Earth Month (index 1)
          poke(0x800DF592, 2) -- Day 2 -> calendar day index 31 (event 4)
        end
        L.press("triangle", 6)
        L.press("-", 30)
        step = 2
        t0 = n
      elseif step == 2 and peek16(0x800DF46C) == 0xFFFF and peek32(0x800DF518) == 0 and L.route_done() then
        if spec.tab == nil then
          step = 99
        else
          for _ = 1, spec.tab do
            L.press("down", 6)
            L.press("-", 12)
          end
          L.press("circle", 6)
          L.press("-", 30)
          step = 3
          t0 = n
        end
      elseif step == 3 and peek16(0x800EC140) == (spec.tab + 1) and peek32(0x800DF518) == 0 and L.route_done() then
        if spec.cal_event then
          poke(0x800E00C0, 30) -- move to day 30, then Right -> day 31 (E mo. 2, event 4)
          L.press("right", 6)
          L.press("-", 25)
          spec.cal_event = nil
          step = 99
        elseif spec.open_entry and spec.open_entry > 0 then
          L.press("circle", 6)
          L.press("-", 25)
          spec.open_entry = spec.open_entry - 1
          if spec.open_entry == 0 then step = 99 end
        elseif spec.sub_presses and spec.sub_presses > 0 then
          L.press("circle", 6)
          L.press("-", 20)
          spec.sub_presses = spec.sub_presses - 1
          if spec.sub_presses == 0 then step = 99 end
        else
          step = 99
        end
      end
    elseif spec.kind == "sky" or spec.kind == "battle" then
      poke(0x800E25AC, 0)
      if step == 1 and not skip_arrival_dlg() and dock_ready() and L.route_done() then
        sky_setup(spec.sky)
        poke16(0x80170C02, 99) -- res[99] Takeoff
        L.press("circle", 6)
        L.press("-", 20)
        step = 2
      elseif step == 2 then
        if peek32(0x800DF390) == 0xFF and peek32(0x800DF398) == 0 then
          t0 = n
          step = 3
        elseif dlg_waiting() and cooldown == 0 and L.route_done() then
          L.press("circle", 6)
          L.press("-", 12)
          cooldown = 18
        end
      elseif step == 3 then
        if spec.kind == "sky" then
          if dlg_waiting() and cooldown == 0 and L.route_done() then
            L.press("circle", 6); L.press("-", 12); cooldown = 18
          end
          if n >= t0 + 180 then step = 99 end
        else
          if n >= t0 + 90 then
            poke32(0x800DF560, spec.enemy or 1)
            poke32(0x800DF398, 3)
            step = 4
            t0 = n
          end
        end
      elseif step == 4 then
        if dlg_waiting() and cooldown == 0 and L.route_done() then
          L.press("circle", 6); L.press("-", 12); cooldown = 18
        end
        if peek32(0x800DF398) == 2 and peek32(0x800DF500) == 0 and n >= t0 + 240 then
          step = 99
        end
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
