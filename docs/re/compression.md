# Compression (`0x80015E40`) and container headers

## LZSS bitstream format (`0x80015E40`)

**verified** by disassembling `SLPS_019.16` `0x80015E40..0x80015FA4` (90 MIPS instructions), decompressing all 2,532
dialogue scripts + EXE/CDIMG text/graphics blocks without error, and roundtrip-testing a Python compressor against 24
real blocks (`work/test_lzss_roundtrip.py`).

There is only **one** compression algorithm in the entire game (`0x80015E40(src=$a0, dst=$a1)`, 34 call sites in EXE):

- **Bitstream order:** MSB-first within each source byte (`mask` steps `0x80, 0x40, ..., 0x01`, reloading a byte from
  `$a0++` whenever `mask == 0x80`).
- **Ring buffer:** 4,096 bytes (`0x1000`) allocated uninitialized on the stack (`addiu $sp, $sp, -0x1000`).
  - Write cursor `rpos` starts at **`1`** (not `0`).
  - **Do not** match uninitialized ring bytes before the first 4,096 output bytes, and **never** emit `ref == 0`
    (`0` is the EOF sentinel). After `rpos` wraps past 4,095, `ring[0]` IS written and may be read during a match that
    starts at a nonzero `ref` and wraps across `0xFFF -> 0x000`.
- **Token loop:**
  1. Read 1 flag bit:
     - **`1` (literal):** read 8 bits (MSB-first) -> byte `b`; write `b` to `*dst++` and `ring[rpos] = b`;
       `rpos = (rpos + 1) & 0xFFF`.
     - **`0` (back-reference / EOF):** read 12 bits (MSB-first) -> `ref`.
       - If `ref == 0`: **stop and return** (remaining bits in the current byte are ignored).
       - Else: read **5 bits** (MSB-first) -> `raw_len`. Copy `count = raw_len + 3` bytes (range **3..34**) sequentially
         from `ring[(ref + i) & 0xFFF]` to `*dst++` and `ring[rpos]`, advancing `rpos = (rpos + 1) & 0xFFF` on each
         byte (self-overlapping RLE copies are supported).

### Recompression notes

- A simple greedy `bytes.rfind` compressor roundtripped all 24 tested blocks (`EXE_0x800AAC24`, `EXE_0x800AB32C`,
  `EXE_0x800AC378`, `CDIMG_e1_83`, and 20 town scripts) with 100% decompress-equal output in 0.75 s, coming within
  ~0.5–1.5% of the original compressed sizes (e.g. `15,181` vs `15,170` B on `e1_83`, `+0 B` on `e3_s1`). Adding lazy
  matching in Phase 3/4 should beat or match the original sizes on every block.
- The **identity build** keeps compressed streams and gaps verbatim. `python -X utf8 tools/check.py --compression`
  also verifies `decompress(compress(raw)) == raw` and exact consumption of the new stream for all 2,532 dialogue
  scripts, the three compressed text tables, the EXE status graphic, seven title/menu screens and distinct
  opcode-0 VRAM pages (`tests/slow_compression.py`). This checks content. Edited streams still need a size
  check against their allocation before insertion.

## Sub-block container headers (`CDIMG.BIN`)

Compressed sub-blocks inside `CDIMG.BIN` chunks use two fixed-header offset-table formats (**verified** by exact
decompressed-size match to `offs[1] - offs[0]` across all containers):

1. **Dialogue script containers (`0x800`-byte header):**
   - `uint32[512]` little-endian byte offsets relative to `container_start + 0x800` (unused trailing entries are `0`).
   - Used by all 24 `CDIMG.BIN` script containers (`16` towns + `7` sky/race areas + `entry[97]+70`).
   - Loaded by `0x8001BBC4..0x8001BDBC`: for script ID `id >= 100`, reads `offs[id - 100]` and decompresses to
     `0x80171800`.
2. **Asset/model/screen containers (`0x80`-byte header):**
   - `uint32[32]` little-endian byte offsets relative to `container_start + 0x80` (unused trailing entries are `0`).
   - Used by `entry[97]+0` (Title/Logo/Option/Museum screens), `entries 53..76` (enemy/Tapler packs loaded to
     `0x800F4000`, unpacked at `0x8001D058`), and 3D/model sub-packs inside town & sky chunks.
3. **EXE resident script table (`0x800A864C`):**
   - `uint32[100]` little-endian byte offsets relative to `0x800A7B14` (file `0x098314`), no embedded header; used for
     script IDs `0..99`.
