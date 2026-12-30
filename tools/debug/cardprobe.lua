-- Append after warp.lua on save_screen. Use only emu.py's blank scratch card.
local m=PCSX.getMemPtr()
local phase=0
L.on_frame(function(n)
  local mode=m[0xe00c1]
  if n<2700 or not L.route_done() then return end
  if n%20==0 then L.log(string.format("card %02X %02X %02X busy %02X phase %d",m[0xe00c0],mode,m[0xe00c2],m[0xdf62e],phase)) end
  if phase==0 and n>2730 and mode==0 and m[0xe00c2]==0 and m[0xdf62e]==0 then
    L.shot("slots")
    L.press("circle",6)
    L.press("-",20)
    phase=1
  elseif phase==1 and mode==8 and m[0xdf62e]==0 then
    L.shot("confirm")
    L.press("up",6)
    L.press("-",15)
    L.press("circle",6)
    L.press("-",60)
    phase=2
  elseif phase>0 and phase<3 and mode==11 then
    L.shot("saved")
    phase=3
  end
end)
