-- Default craft name check on build/airs_names.cue (tools/names.py), loaded after another script:
--   --script tools/debug/warp.lua --script tools/debug/shipname.lua --var "SCENE='name_entry'"
--       opens the name entry on the craft's slot instead of the hero's, takes the default name, confirms it and logs
--       the slot's glyphs/words when they change. --var "HERO={0xC0,0xE5,0xD4,0xE1}" names the hero first (glyphs: Gran)
--   strview.lua with --var "SHIP={0x52,0xAE,0xB5,0,0x51,0}": puts these glyphs into the slot the way 80044A00..80044AA4 does
local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function w16(a, v) local i = a % 0x200000; mem[i] = v % 256; mem[i + 1] = math.floor(v / 256) end

local last, opened = "", nil
L.on_frame(function(n)
  if SHIP then
    for i = 0, 5 do
      local word = r16(0x800C17CC + 2 * SHIP[i + 1])
      if SHIP[i + 1] == 0 and i < 4 and SHIP[i + 2] ~= 0 then word = 0x8140 end -- a space between letters
      w16(0x800E06F8 + 2 * (18 + i), word)
    end
    return
  end
  w16(0x800DF626, 3)
  if r8(0x800ECD30) == 0xD4 then
    opened = opened or n
    if n == opened + 120 then L.press("triangle", 6) end -- Default
    if n == opened + 240 then L.press("start", 6) end
  elseif HERO and n > 1000 then
    for i = 0, 5 do w16(0x800E2560 + 2 * i, 0xF000 + (HERO[i + 1] or 0)) end
  end
  local now = ""
  for i = 18, 23 do now = now .. string.format(" %04X/%04X", r16(0x800E2560 + 2 * i), r16(0x800E06F8 + 2 * i)) end
  if opened then
    now = now .. " offered"
    for i = 18, 23 do now = now .. string.format(" %02X", r8(0x800A71FC + i)) end
  end
  if now ~= last then L.log("SHIP f=" .. n .. now); last = now end
end)
