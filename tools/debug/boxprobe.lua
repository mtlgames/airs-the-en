-- Only for temporary states made from the same marker build. Run one of the
-- game's own draw tasks in place of the main task to inspect rare panels.
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local function words(a) return ffi.cast("uint32_t*", mem + a % 0x200000) end
local function half(a, v) ffi.cast("uint16_t*", mem + a % 0x200000)[0] = v end
local gp = 0xdeec8
local funcs = {rewards=0x7dab4, level_up=0x7cf88, inventory_full=0x7d6e8,
               battle_skills=0x7fa7c, attacks=0x78e04, retire=0x31d6c}
local function draw(pc, arg)
  local code = words(0x1d3680)
  -- Save ra, call the real drawer with a0=arg and a1=0, then return to scheduler.
  -- Uses verified-free tail of engine_ram (0x801D3680..0x801D36FF) so it never touches Phase 7 code at 0x800A3588.
  local init = PANEL=="attacks" and (0x0c000000+0x76f08/4) or 0
  local op = {0x27bdffe8,0xafbf0014,init,0,0x24040000+arg,0x0c000000+pc/4,0x00002821,
              0x8fbf0014,0x27bd0018,0x03e00008,0}
  for i,v in ipairs(op) do code[i-1] = v end
  words(0xeb530)[0] = 0x801d3680
  half(0xeb534,0x8040)
end

L.on_frame(function(n)
  if n == 5 then
    L.log(string.format("main=%08X actor=%08X",words(0xeb620)[0],words(0xdf530)[0]))
    if PANEL == "hud_g7" then
      -- Showcase every G7 battle/sky HUD sprite (sid 768..798) through the game's real 0x80078D9C renderer
      local sids = {
        -- Row 1..3: 15 status badges (32x16) + 5 stat buffs (32x16)
        768,769,770,771,772,773,774,775,776,777,778,779,780,781,782,
        785,786,787,788,789,
        -- Large banners: 2 HOURS PASS..., GROUNDED, GUNS WILD! (5 tiles), OFFICIAL REPAIR DONE!!
        791, 792, 793,794,795,796,797, 798,
      }
      local pos = {}
      for idx = 1, 20 do
        local c = (idx - 1) % 5
        local r = math.floor((idx - 1) / 5)
        pos[idx] = { 40 + c * 60, 20 + r * 20 }
      end
      pos[21] = { 160, 108 } -- sid 791: 2 HOURS PASS... (192x32, centered)
      pos[22] = { 76, 144 }  -- sid 792: GROUNDED (128x32, centered)
      for k = 0, 4 do pos[23 + k] = { 164 + k * 32, 144 } end -- sid 793..797: GUNS WILD!
      pos[28] = { 160, 184 } -- sid 798: OFFICIAL REPAIR DONE!! (224x32, centered)
      -- Copy all 6 words from an active 0x80018ca4 template; upper half of obj[2] is 0x1010 (1.0x scale!)
      for idx, sid in ipairs(sids) do
        local slot = 380 + idx - 1
        local base = 0xeb530 + slot * 24
        local obj = words(base)
        local xy = pos[idx]
        obj[0] = 0x80018c9c
        obj[1] = 0x0040 + (xy[1] * 16) * 65536
        obj[2] = 0x10100000 + (xy[2] * 16)
        obj[3] = sid
        obj[4] = 0
        obj[5] = 0
        -- Initialize POLY_FT4 RGB to neutral 0x80,0x80,0x80 in 0x800E5CB0 + slot*40
        local pkt = 0xe5cb0 + slot * 40
        mem[pkt + 4] = 0x80; mem[pkt + 5] = 0x80; mem[pkt + 6] = 0x80
      end
      words(0xdf500)[0] = 0
      mem[0xe25ae] = 0
    elseif funcs[PANEL] then
      local arg = 0x100
      if PANEL == "retire" then
        arg = 0
        words(0x170800)[0] = 0xffffffff
      else
        for _,v in ipairs({0x326,0x328,0x32a,0x33e,0x4d8}) do half(gp+v,0) end
        half(gp+0x6fc,0x100)
        half(0xe37a8,99)
        mem[0xe3898+0x54]=0
        mem[0xe3898+0x46]=7 -- scroll through skill 11, including a ten-cell name
        for i=0,2 do mem[0xe38d4+i]=2+2*i end
        half(0xe3898+0x70,0x41)
      end
      draw(funcs[PANEL],arg)
    end
  end
  if n >= 7 and n < 20 then
    if PANEL=="level_up" then half(gp+0x49a,95) end
    if PANEL=="inventory_full" then half(gp+0x49c,111) end
  end
  if n == 10 and (PANEL=="attacks" or PANEL=="rewards" or PANEL=="retire") then words(0xeb530)[0]=0x80078d9c end
  -- The scheduler can already have retired a task by the frame displaying
  -- its last GPU packets. Check the live slots throughout the draw interval.
  if n>=6 and n<=30 then
    local count=0
    for i=0,0x1ff do
      local obj=words(0xeb530+i*24)
      local glyph=obj[3]%65536
      if obj[1]%65536~=0 and glyph>0xf000 and glyph<=0xf8ff then
        count=count+1
        if n==10 or n==15 then
          L.log(string.format("SPRITE %d %03x %04x %04x %04x",n,i,glyph,math.floor(obj[1]/65536),obj[2]%65536))
        end
      end
    end
    L.log(string.format("SPRITES %d %d",n,count))
  end
end)
