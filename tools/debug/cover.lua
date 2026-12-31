-- Fast headless in-emulator text coverage runner for The Airs (PS1, SLPS-01916).
-- Renders every dialogue / LE-SJIS record in QUEUE_FILE through the game's real dialogue engine
-- (0x8001A520 -> 0x8001AE74 -> pairs.asm -> VRAM) and optionally renders every bitmap/strip token
-- in STRIP_FILE through the game's real sprite/narrow-strip engine (0x800183E4 -> engine_ram.asm -> VRAM),
-- logging "TEXT <hex_id>" for textcover.py only AFTER the PS1 engine finishes rendering each entry.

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
local function words(a) return ffi.cast("uint32_t*", mem + a % 0x200000) end

local SCRIPT_BUF = 0x80171800
local DLG_PTR    = 0x800DF500
local DLG_SPEED  = 0x800E25AC
local DLG_ACTIVE = 0x800E25AE
local DLG_WAIT   = 0x800E25AF
local DLG_COL    = 0x800E25A9
local DLG_ROW    = 0x800E25AA
local DLG_COLOR  = 0x800E25AB

local queue = {}
if QUEUE_FILE and QUEUE_FILE ~= "" then
  local path = (QUEUE_FILE:match("^%a:") or QUEUE_FILE:match("^/")) and QUEUE_FILE or (ROOT .. QUEUE_FILE)
  local f = assert(io.open(path, "rb"), "cover: cannot open " .. path)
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
  L.log(string.format("COVER loaded %d dialogue/table records", #queue))
end

-- Optional bitmap/strip queue: repeated <u32 id><u8 marker><u8 id_lo>
local strips = {}
if STRIP_FILE and STRIP_FILE ~= "" then
  local path = (STRIP_FILE:match("^%a:") or STRIP_FILE:match("^/")) and STRIP_FILE or (ROOT .. STRIP_FILE)
  local f = assert(io.open(path, "rb"), "cover: cannot open " .. path)
  local data = f:read("*a")
  f:close()
  local pos = 1
  while pos + 5 <= #data do
    local b1, b2, b3, b4, m, lo = data:byte(pos, pos + 5)
    local id = b1 + b2 * 256 + b3 * 65536 + b4 * 16777216
    pos = pos + 6
    strips[#strips + 1] = { id = id, m = m, lo = lo }
  end
  L.log(string.format("COVER loaded %d bitmap/strip records", #strips))
end

local phase = 0
local t0 = 0
local qidx = 1
local sidx = 1
local cur_end = 0
local cur_id = 0
local stall = 0

local function load_dlg(idx)
  local item = queue[idx]
  if not item then return false end
  local body = item.data
  if #body > 10000 then body = body:sub(1, 10000) end
  write_bytes(SCRIPT_BUF, body .. "\x81\x97\x83\xC3")
  cur_id = item.id
  cur_end = SCRIPT_BUF + #body
  w32(DLG_PTR, SCRIPT_BUF)
  w8(DLG_SPEED, 0)
  w8(DLG_COL, 0)
  w8(DLG_ROW, 0)
  w8(DLG_COLOR, 0x0F)
  w8(DLG_WAIT, 0)
  stall = 0
  return true
end

local function spawn_strip_batch(start_idx)
  -- Render up to 8 strip records at once through the game's real 0x800183E4 -> engine_ram.asm sprite path
  local count = 0
  for k = 0, 7 do
    local item = strips[start_idx + k]
    local s0 = 380 + k * 2
    local s1 = s0 + 1
    if item then
      local y = 24 + k * 20
      for j, sid in ipairs({ 0xF000 + item.m, 0xF000 + item.lo }) do
        local slot = s0 + j - 1
        local obj = words(0xeb530 + slot * 24)
        obj[0] = 0x80018c9c
        obj[1] = 0x0490 + ((32 + (j - 1) * 8) * 16) * 65536
        obj[2] = 0x10100000 + (y * 16)
        obj[3] = sid
        obj[4] = 0
        obj[5] = 0
        local pkt = 0xe5cb0 + slot * 40
        mem[pkt + 4] = 0x80; mem[pkt + 5] = 0x80; mem[pkt + 6] = 0x80
      end
      count = count + 1
    else
      words(0xeb530 + s0 * 24)[1] = 0
      words(0xeb530 + s1 * 24)[1] = 0
    end
  end
  return count
end

L.on_frame(function(n)
  local task = r32(0x800EB620)
  local st = r16(0x800EB62E)

  if phase == 0 and task == 0x800353C0 and st == 0 then
    w8(0x800E00C1, 0xFF)
    w16(0x800DF588, 0)
    w16(0x800DF534, 0)
    local b1 = 0x800E2318 + math.floor(0x144 / 8)
    local b2 = 0x800E2318 + math.floor(0x2C4 / 8)
    w8(b1, bit.band(r8(b1), bit.bnot(bit.lshift(1, 0x144 % 8))))
    w8(b2, bit.band(r8(b2), bit.bnot(bit.lshift(1, 0x2C4 % 8))))
    w16(0x800EB62E, 0x50)
    phase = 1
    return
  end

  if phase == 1 and r16(0x800DF590) == 11 and task == 0x800201D4 and r8(0x800E00C1) == 0 and r32(0x800DF518) == 0 then
    t0 = n
    phase = 2
    return
  end

  if phase == 2 and n >= t0 + 5 then
    if #queue > 0 then
      w8(DLG_SPEED, 0)
      w16(0x80170C02, 2)
      L.press("circle", 6)
      L.press("-", 10)
      phase = 3
    elseif #strips > 0 then
      phase = 10
    else
      L.stop()
    end
    return
  end

  if phase == 3 then
    if r32(DLG_PTR) ~= 0 then
      qidx = 1
      load_dlg(1)
      phase = 4
    end
    return
  end

  if phase == 4 then
    w8(DLG_SPEED, 0)
    local ptr = r32(DLG_PTR)
    local wf = r8(DLG_WAIT)
    stall = stall + 1
    if ptr == 0 then
      -- Closed unexpectedly; log and reopen if more remain
      L.log(string.format("TEXT %08X", cur_id))
      qidx = qidx + 1
      if qidx <= #queue then
        w16(0x80170C02, 2)
        L.press("circle", 6); L.press("-", 10)
        phase = 3
      elseif #strips > 0 then
        phase = 10
      else
        L.log("COVER done dialogue f=" .. n)
        L.stop()
      end
      return
    end
    if wf == 0xFF or wf == 0x80 or stall >= 60 then
      local at_end = (ptr >= cur_end + 2) or (r8(ptr) == 0x83 and r8(ptr + 1) == 0xC3) or (stall >= 60)
      if at_end then
        L.log(string.format("TEXT %08X", cur_id))
        qidx = qidx + 1
        if qidx <= #queue then
          load_dlg(qidx)
        else
          w32(DLG_PTR, 0)
          w8(DLG_ACTIVE, 0)
          if #strips > 0 then
            phase = 10
            t0 = n
          else
            L.log("COVER done dialogue (" .. #queue .. ") f=" .. n)
            L.stop()
          end
        end
      else
        -- Mid-entry page break: clear wait & cursor so the engine renders the next page immediately
        w8(DLG_COL, 0)
        w8(DLG_ROW, 0)
        w8(DLG_WAIT, 0)
        stall = 0
      end
    end
    return
  end

  if phase == 10 then
    -- Render 8 bitmap/strip records per 2 frames through the real sprite engine
    if (n - t0) % 2 == 0 then
      if sidx > #strips then
        L.log("COVER done strips (" .. #strips .. ") f=" .. n)
        L.stop()
        return
      end
      local batch = spawn_strip_batch(sidx)
      for k = 0, batch - 1 do
        L.log(string.format("TEXT %08X", strips[sidx + k].id))
      end
      sidx = sidx + batch
    end
  end
end)
