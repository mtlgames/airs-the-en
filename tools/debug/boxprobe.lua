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
  local code = words(0xa3588)
  -- Save ra, call the real drawer with a0=arg and a1=0, then return to scheduler.
  local init = PANEL=="attacks" and (0x0c000000+0x76f08/4) or 0
  local op = {0x27bdffe8,0xafbf0014,init,0,0x24040000+arg,0x0c000000+pc/4,0x00002821,
              0x8fbf0014,0x27bd0018,0x03e00008,0}
  for i,v in ipairs(op) do code[i-1] = v end
  words(0xeb530)[0] = 0x800a3588
  half(0xeb534,0x8040)
end

L.on_frame(function(n)
  if n == 5 then
    L.log(string.format("main=%08X actor=%08X",words(0xeb620)[0],words(0xdf530)[0]))
    if funcs[PANEL] then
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
