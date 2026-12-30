-- String Viewer for The Airs (PS1, SLPS-01916): renders any script ID or raw string queue through the game's own
-- dialogue box from a cold boot (no --debugger needed!), shooting every page and logging "TEXT <hex_id>" for textcover.py.
--
-- Usage 1 (binary queue built by tools/debug/strview.py -- works for ALL 2,532 scripts & LE-SJIS tables, bypassing flags):
--   emu.py build/airs_en.cue --out work/qa/strview --script tools/debug/strview.lua \
--       --var "QUEUE_FILE='work/qa/strview/queue.bin'" --frames 6000 --sheet
--
-- Usage 2 (direct script IDs in a Town container, e.g. resident 0..99 or town 100+):
--   emu.py build/airs_en.cue --out work/qa/strview --script tools/debug/strview.lua \
--       --var "TOWN=0" --var "SCRIPT_IDS='2,99,100,101'" --frames 6000 --sheet

local ffi = require("ffi")
local mem = PCSX.getMemPtr()

local function r8(a) return mem[a % 0x200000] end
local function r16(a) local i = a % 0x200000; return mem[i] + mem[i + 1] * 256 end
local function r32(a)
  local i = a % 0x200000
  return mem[i] + mem[i + 1] * 256 + mem[i + 2] * 65536 + mem[i + 3] * 16777216
end
local function w8(a, v) mem[a % 0x200000] = v % 256 end
local function w16(a, v) local i = a % 0x200000; mem[i] = v % 256; mem[i + 1] = math.floor(v / 256) % 256 end
local function w32(a, v)
  local i = a % 0x200000
  mem[i] = v % 256
  mem[i + 1] = math.floor(v / 256) % 256
  mem[i + 2] = math.floor(v / 65536) % 256
  mem[i + 3] = math.floor(v / 16777216) % 256
end
local function write_bytes(a, s)
  local base = a % 0x200000
  for i = 1, #s do mem[base + i - 1] = s:byte(i) end
end

local SCRIPT_BUF = 0x80171800
local DLG_PTR    = 0x800DF500
local DLG_SPEED  = 0x800E25AC
local DLG_ACTIVE = 0x800E25AE
local DLG_WAIT   = 0x800E25AF
local DLG_COL    = 0x800E25A9
local DLG_ROW    = 0x800E25AA
local DLG_COLOR  = 0x800E25AB

-- Load binary queue if QUEUE_FILE is provided: repeated <u32 id><u16 len><bytes>
local queue = {}
if QUEUE_FILE and QUEUE_FILE ~= "" then
  local path = (QUEUE_FILE:match("^%a:") or QUEUE_FILE:match("^/")) and QUEUE_FILE or (ROOT .. QUEUE_FILE)
  local f = assert(io.open(path, "rb"), "strview: cannot open " .. path)
  local data = f:read("*a")
  f:close()
  local pos = 1
  while pos + 5 <= #data do
    local b1, b2, b3, b4, l1, l2 = data:byte(pos, pos + 5)
    local id = b1 + b2 * 256 + b3 * 65536 + b4 * 16777216
    local len = l1 + l2 * 256
    pos = pos + 6
    local payload = data:sub(pos, pos + len - 1)
    pos = pos + len
    queue[#queue + 1] = { id = id, data = payload }
  end
  L.log(string.format("STRVIEW loaded %d records from %s", #queue, QUEUE_FILE))
end

-- Parse direct script IDs if SCRIPT_IDS or FROM_ID/TO_ID is provided
local script_ids = {}
if SCRIPT_IDS and SCRIPT_IDS ~= "" then
  for tok in SCRIPT_IDS:gmatch("[^,]+") do
    script_ids[#script_ids + 1] = tonumber(tok)
  end
elseif FROM_ID then
  local to_id = TO_ID or FROM_ID
  for id = FROM_ID, to_id do script_ids[#script_ids + 1] = id end
end

local mode = (#queue > 0) and "queue" or "scripts"
local town_id = TOWN or 0
local phase = 0
local qidx = 1
local page = 0
local wait_frames = 0
local idle_frames = 0
local press_cooldown = 0
local cur_id = nil
local cur_end = 0
local t0 = 0

local function load_queue_item(idx)
  local item = queue[idx]
  if not item then return false end
  -- Ensure payload fits inside 0x80171800..0x80173FFF (10,240 B)
  local body = item.data
  if #body > 10000 then body = body:sub(1, 10000) end
  -- Append ＠ (0x81 0x97) + ε (0x83 0xC3) if not already terminated
  local tail = "\x81\x97\x83\xC3"
  local full = body .. tail
  write_bytes(SCRIPT_BUF, full)
  cur_id = item.id
  cur_end = SCRIPT_BUF + #body -- right before our trailing ＠ε
  page = 0
  w32(DLG_PTR, SCRIPT_BUF)
  w8(DLG_SPEED, 0)
  w8(DLG_COL, 0)
  w8(DLG_ROW, 0)
  w8(DLG_COLOR, 0x0F)
  L.log(string.format("TEXT %08X f=%d len=%d", cur_id, L.frame, #body))
  return true
end

L.on_frame(function(n)
  local task = r32(0x800EB620)
  local st = r16(0x800EB62E)
  if press_cooldown > 0 then press_cooldown = press_cooldown - 1 end

  -- Phase 0: wait for Title screen idle, warp into target Town
  if phase == 0 and task == 0x800353C0 and st == 0 then
    w8(0x800E00C1, 0xFF)
    w16(0x800DF588, town_id)
    w16(0x800DF534, town_id)
    -- Clear Welcand mid/late flags when targeting town 0
    if town_id == 0 then
      local b1 = 0x800E2318 + math.floor(0x144 / 8)
      local b2 = 0x800E2318 + math.floor(0x2C4 / 8)
      w8(b1, bit.band(r8(b1), bit.bnot(bit.lshift(1, 0x144 % 8))))
      w8(b2, bit.band(r8(b2), bit.bnot(bit.lshift(1, 0x2C4 % 8))))
    end
    w16(0x800EB62E, 0x50)
    phase = 1
    L.log("STRVIEW warp town " .. town_id .. " f=" .. n)
    return
  end

  -- Phase 1: wait for Town Dock interactive (c1 == 0 and fade == 0)
  if phase == 1 and r16(0x800DF590) == 11 and task == 0x800201D4 and r8(0x800E00C1) == 0 and r32(0x800DF518) == 0 then
    t0 = n
    phase = 2
    return
  end

  -- Phase 2: settle 5 frames then start viewer
  if phase == 2 and n >= t0 + 5 then
    if MARKER_NAMES then
      -- Exercise odd-length and max-length substitutions even on a warp that
      -- bypasses name entry. Use the game's own sprite -> SJIS table.
      for i=0,11 do
        local glyph=r8(0x800A71FC+i)
        if i>=6 then glyph=0xd0 end -- W
        w16(0x800E06F8+2*i,r16(0x800C17CC+2*glyph))
      end
    end
    w8(DLG_SPEED, 0)
    if mode == "queue" then
      -- Trigger res[2] once to initialize the game's dialogue window cleanly, then swap buffer on first active frame
      w16(0x80170C02, 2)
      L.press("circle", 6)
      L.press("-", 10)
      phase = 3
      L.log("STRVIEW open box f=" .. n)
    else
      phase = 10
    end
    return
  end

  -- QUEUE MODE: Phase 3 = wait for box to open, immediately swap in queue[1]
  if phase == 3 then
    if r32(DLG_PTR) ~= 0 then
      if not load_queue_item(1) then L.stop(); return end
      qidx = 1
      wait_frames = 0
      phase = 4
    end
    return
  end

  -- QUEUE MODE: Phase 4 = step through pages and records
  if phase == 4 then
    w8(DLG_SPEED, 0)
    local ptr = r32(DLG_PTR)
    local wf = r8(DLG_WAIT)
    local act = r8(DLG_ACTIVE)
    if ptr == 0 then
      -- Box closed unexpectedly; re-open if more items remain
      if qidx < #queue then
        qidx = qidx + 1
        w16(0x80170C02, 2)
        L.press("circle", 6)
        L.press("-", 10)
        phase = 5
      else
        L.log("STRVIEW done queue f=" .. n)
        L.stop()
      end
      return
    end
    -- Waiting at ＠ (0xFF), ☆ (0x80), or choice (act == 0x80)
    if (wf == 0xFF or wf == 0x80 or act == 0x80) and press_cooldown == 0 then
      wait_frames = wait_frames + 1
      if wait_frames == 4 then
        page = page + 1
        L.shot(string.format("str_%08X_p%02d", cur_id, page))
        -- Check if we reached our trailing ＠ε (ptr points at ε = cur_end + 2)
        local at_end = (ptr >= cur_end + 2) or (r8(ptr) == 0x83 and r8(ptr + 1) == 0xC3)
        if at_end then
          qidx = qidx + 1
          if qidx <= #queue then
            -- Swap buffer while paused at ＠; pressing circle clears box and starts next string!
            local item = queue[qidx]
            local body = item.data
            if #body > 10000 then body = body:sub(1, 10000) end
            write_bytes(SCRIPT_BUF, body .. "\x81\x97\x83\xC3")
            cur_id = item.id
            cur_end = SCRIPT_BUF + #body
            page = 0
            w32(DLG_PTR, SCRIPT_BUF)
            L.log(string.format("TEXT %08X f=%d len=%d", cur_id, n, #body))
            L.press("circle", 4)
            L.press("-", 6)
            press_cooldown = 12
            wait_frames = 0
          else
            L.log("STRVIEW done queue (" .. #queue .. " items) f=" .. n)
            L.stop()
          end
        else
          -- Mid-record page wait or choice: advance
          L.press("circle", 4)
          L.press("-", 6)
          press_cooldown = 12
          wait_frames = 0
        end
      end
    else
      wait_frames = 0
    end
    return
  end

  if phase == 5 then
    if r32(DLG_PTR) ~= 0 then
      load_queue_item(qidx)
      wait_frames = 0
      phase = 4
    end
    return
  end

  -- DIRECT SCRIPT_IDS MODE: Phase 10 = trigger each script ID in turn
  if phase == 10 then
    w8(DLG_SPEED, 0)
    local ptr = r32(DLG_PTR)
    if ptr == 0 then
      idle_frames = idle_frames + 1
      if idle_frames >= 15 and press_cooldown == 0 then
        if qidx > #script_ids then
          L.log("STRVIEW done scripts (" .. #script_ids .. ") f=" .. n)
          L.stop()
          return
        end
        local sid = script_ids[qidx]
        qidx = qidx + 1
        cur_id = town_id * 0x10000 + sid
        page = 0
        idle_frames = 0
        w16(0x80170C02, sid)
        L.log(string.format("TEXT %08X f=%d script=%d", cur_id, n, sid))
        L.press("circle", 6)
        L.press("-", 10)
        press_cooldown = 18
      end
    else
      idle_frames = 0
      local wf = r8(DLG_WAIT)
      local act = r8(DLG_ACTIVE)
      if (wf == 0xFF or wf == 0x80 or act == 0x80) and press_cooldown == 0 then
        wait_frames = wait_frames + 1
        if wait_frames == 4 then
          page = page + 1
          L.shot(string.format("scr_%02d_%04d_p%02d", town_id, cur_id % 0x10000, page))
          L.press("circle", 4)
          L.press("-", 6)
          press_cooldown = 12
          wait_frames = 0
        end
      else
        wait_frames = 0
      end
    end
  end
end)
