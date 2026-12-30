# *The Airs* (`SLPS-01916`) PS1 Memory Card Save Layout

**verified** from disassembly of `SLPS_019.16` save packer (`0x8003827C..0x8003897C`) and loader/verifier
(`0x80037B38..0x80038278`).

## Memory Card Container (`.mcd`, 131,072 bytes)

Standard 16-block PS1 memory card (`16 × 8,192 B`):
- **Block 0 (`0x0000..0x1FFF`):**
  - Frame `0` (`0x0000..0x007F`): `"MC"` header + XOR checksum at `+0x7F`.
  - Frames `1..15` (`slot * 0x80`): directory entries (`+0x00` state `0x51` = first block in use, `+0x04` u32 size
    `0x2000`, `+0x08` u16 next `0xFFFF`, `+0x0A` filename `BISLPS-0191600000000A`..`O`, `+0x7F` XOR of `0x00..0x7E`).
- **Save Block `slot` (`slot * 0x2000`, `8,192 B`):**
  - `+0x0000..+0x01FF` (`512 B`): PS1 `SC` save header (`53 43 11 01`, 64-byte BE-SJIS title at `+0x04..+0x43`,
    player name 6 BE-SJIS chars at `+0x0E..+0x19`, 16-color CLUT at `+0x60..+0x7F`, 16×16 4bpp icon at `+0x80..+0xFF`).
  - `+0x0200..+0x0B5F` (`0x960` = `2,400 B`): game save payload.
  - `+0x0B60..+0x0B63` (`4 B`, u32 LE): **game checksum** = `sum(payload[0x000:0x960]) & 0xFFFFFFFF`.
    Loader `0x80038254..0x80038278` computes `sum - stored` and requires `0`.

## Payload Field Map (offsets relative to `+0x0200` inside the save block)

| Payload offset | Size / Type | RAM Address | Purpose |
|---:|---|---|---|
| `0x000` | `u32` | `0x800DF4DC` | In-game clock / elapsed time |
| `0x004` | `u16` | `0x800DF62C` | Cannonball / clear progress (`0..9`; `>= 10` = cleared / museum save when flag `0x144` clear) |
| `0x006` | `u16[24]` | `0x800E2560` | 4 names × 6 chars in 1-byte sprite IDs (`0xF000 + glyph_idx`; `0xF000` = space): Player, Airan, Picky, Tapler |
| `0x048` | `u32` | `0x800DF464` | Player Air (money, `0..999999`) |
| `0x04C` | `u32[6]` | `0x800E3CE8` | 6 Cannonball race record times |
| `0x064` | `u16[24]` | `0x800E06F8` | 4 names × 6 chars in LE-SJIS (`0x8280` = space): Player, Airan, Picky, Tapler (used by dialogue `★X`) |
| `0x0A2` | `u16[8]` | `0x800DFF98` | Equipped Tapler parts (8 slots) |
| `0x0B8` | `u16[256]` | `0x800E1D20` | Inventory (`0xFFFF` = empty slot; item/part IDs `0..231`) |
| `0x3D8` | `u16` | `0x800DF588` | Current town ID (`0..15`) |
| `0x3DA` | `u16` | `0x800DF534` | Current town/region ID (`0..13`, or `14`/`15` for Welcand mid/late) |
| `0x3DC` | `u16` | `0x800DF590` | Current location/room ID inside town |
| `0x3E8` | `u8[256]` | `0x800E1B10` | Inventory item quantities (`0` = empty, `1..99`; pairs 1:1 with `0x800E1D20`!) |
| `0x578` | `u8[512]` | `0x800E2318` | **Event flag bitfield** (`4,096` bits; flag `N` = bit `(N & 7)` of byte `N >> 3`, verified `0x800167BC`) |
| `0x778` | `u16` | `0x800DF3C8` (u8) | Mode / story byte (`●N` script op) |
| `0x818` | `u8[128]` | `0x800E1CA0` | Unlocked God Skills / sky / museum flags |
| `0x898` | `u8` | `0x800DF470` | Fame / popularity (`0..99`) |
| `0x89A` | `u8` | `0x800DF58C` (u16) | Condition counter / state |
| `0x89C` | `u8` | `0x800DF614` (u16) | Condition counter / state |
| `0x8A0` | `u8[3]` | `0x800E21C8 + i*0x18` | Levels of the 3 crew members (`i = 0..2`) |
| `0x8A4..0x8D3` | `7 × u16[3]` | `0x800E21CA..0x800E21D8 + i*0x18` | 7 stats × 3 crew members (stride `6 B` per stat, `2 B` per member) |
| `0x8E8` | `u32[3]` | `0x800E21DC + i*0x18` | EXP of the 3 crew members (`i = 0..2`) |
| `0x8FC` | `u16[32]` | `0x800E3758` | Part tuning levels / records |
| `0x960` | `u32` | (checksum) | Additive byte sum of payload `0x000..0x95F` |
