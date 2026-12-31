; SLPS-01916 resident narrow-strip engine, unpacked at boot to 0x801D1000..0x801D37FF (10,240 B).
; 0x801D3700..0x801D37FF holds the 16-slot VRAM strip cache state (256 B).
.psx
.create "build/engine_ram.bin", 0x801D1000

CACHE_STATE equ 0x801D3700  ; +0: i16 skip_slot, +2: u8 shift_flag, +3: u8 next_slot
CACHE_SLOTS equ 0x801D3710  ; 16 * 4 B: u16 str_id (0xFFFF=empty), u8 width_px, u8 pad
NUM_SLOTS   equ 16

; Fixed entry jump table (called from SLPS_019.16 hooks)
.org 0x801D1000
    j sprite_f000_hook
    nop
.org 0x801D1008
    j sprite_shift_hook
    nop
.org 0x801D1010
    j moveimage_npc
    nop
.org 0x801D1018
    j moveimage_cat
    nop
.org 0x801D1020
    j moveimage_teams1
    nop
.org 0x801D1028
    j moveimage_teams2
    nop
.org 0x801D1030
    j fmv_cache_reset
    nop
.org 0x801D1038
    j cache_clear
    nop
.org 0x801D1040
    j cal_char_hook
    nop

; ---------------------------------------------------------------------------
; cache_clear(): reset skip_slot=-1, shift_flag=0, next_slot=0, all 16 entries=0xFFFF
; Leaf function; clobbers $v0, $v1, $t0, $t1.
; ---------------------------------------------------------------------------
cache_clear:
    la    $t0, CACHE_STATE
    addiu $v0, $zero, -1
    sh    $v0, 0($t0)
    sb    $zero, 2($t0)
    sb    $zero, 3($t0)
    addiu $t0, $t0, 0x10
    addiu $t1, $t0, (NUM_SLOTS * 4)
    addiu $v0, $zero, -1
@@clr:
    sw    $v0, 0($t0)
    addiu $t0, $t0, 4
    bne   $t0, $t1, @@clr
    nop
    jr    $ra
    nop

; Called from 0x80034B2C (FMV VRAM clear), replaces `jal 0x80016720`
fmv_cache_reset:
    addiu $sp, $sp, -24
    sw    $ra, 20($sp)
    sw    $a0, 16($sp)
    sw    $a1, 12($sp)
    sw    $a2, 8($sp)
    sw    $a3, 4($sp)
    jal   cache_clear
    nop
    lw    $a3, 4($sp)
    lw    $a2, 8($sp)
    lw    $a1, 12($sp)
    lw    $a0, 16($sp)
    lw    $ra, 20($sp)
    addiu $sp, $sp, 24
    j     0x80016720
    nop

; ---------------------------------------------------------------------------
; decode_marker($v0 = byte) -> $v0 = page (0, 1, 2) or -1
; Markers: 0xF9 -> 0, 0xFA -> 1, 0xB6 -> 2
; Leaf; clobbers $v0, $v1.
; ---------------------------------------------------------------------------
decode_marker:
    addiu $v1, $zero, 0xF9
    beq   $v0, $v1, @@m0
    addiu $v1, $zero, 0xFA
    beq   $v0, $v1, @@m1
    addiu $v1, $zero, 0xB6
    beq   $v0, $v1, @@m2
    nop
    jr    $ra
    addiu $v0, $zero, -1
@@m0:
    jr    $ra
    move  $v0, $zero
@@m1:
    jr    $ra
    addiu $v0, $zero, 1
@@m2:
    jr    $ra
    addiu $v0, $zero, 2

; ---------------------------------------------------------------------------
; render_strip($a0 = str_id, $a1 = vram_x, $a2 = vram_y, $a3 = max_w_px) -> $v0 = width_px (even, 8..max_w_px)
; Rasterizes ASCII string str_id in 4bpp (ink=15, shadow=14, bg=0) and uploads via LoadImage.
; Preserves $s0..$s7, $ra.
; Stack layout (696 B):
;   0x00..0x0F: outgoing arg save area
;   0x10..0x17: RECT (x, y, w_hw, h)
;   0x18..0x297: 640-byte 4bpp pixel buffer (up to 80x16)
;   0x298..0x2B7: saved $s0..$s6, $ra (8 words = 32 B -> total 0x2B8 = 696 B)
; ---------------------------------------------------------------------------
render_strip:
    addiu $sp, $sp, -0x2B8
    sw    $ra, 0x2B4($sp)
    sw    $s6, 0x2B0($sp)
    sw    $s5, 0x2AC($sp)
    sw    $s4, 0x2A8($sp)
    sw    $s3, 0x2A4($sp)
    sw    $s2, 0x2A0($sp)
    sw    $s1, 0x29C($sp)
    sw    $s0, 0x298($sp)

    ; Fill RECT at 0x10($sp)
    sh    $a1, 0x10($sp)        ; vram_x
    sh    $a2, 0x12($sp)        ; vram_y
    srl   $v0, $a3, 2           ; w_hw = max_w_px / 4
    sh    $v0, 0x14($sp)
    addiu $v0, $zero, 16
    sh    $v0, 0x16($sp)

    ; Zero 640-byte buffer at 0x18($sp)
    addiu $t0, $sp, 0x18
    addiu $t1, $t0, 640
@@zloop:
    sw    $zero, 0($t0)
    addiu $t0, $t0, 4
    bne   $t0, $t1, @@zloop
    nop

    ; Look up string pointer: s0 = str_pool + str_offs[str_id]
    la    $t0, str_offs
    sll   $v0, $a0, 1
    addu  $t0, $t0, $v0
    lhu   $v0, 0($t0)
    la    $s0, str_pool
    addu  $s0, $s0, $v0

    move  $s1, $zero            ; s1 = pen_x
    move  $s2, $a3              ; s2 = max_w_px
    srl   $s3, $a3, 1           ; s3 = row stride in bytes (max_w_px / 2)
    addiu $s4, $sp, 0x18        ; s4 = buf base
    la    $s5, font_tbl         ; s5 = font table (94 * 12 B, chars 33..126)

@@char_loop:
    lbu   $t0, 0($s0)
    addiu $s0, $s0, 1
    beqz  $t0, @@done_draw
    addiu $v0, $zero, 32
    beq   $t0, $v0, @@space
    addiu $t0, $t0, -33
    sltiu $v0, $t0, 94
    beqz  $v0, @@char_loop
    nop

    ; Glyph ptr = s5 + t0 * 12
    sll   $v0, $t0, 1
    addu  $v0, $v0, $t0         ; *3
    sll   $v0, $v0, 2           ; *12
    addu  $t1, $s5, $v0         ; t1 = glyph ptr
    lbu   $s6, 0($t1)           ; s6 = ink_w (1..5)
    addiu $t1, $t1, 1           ; t1 -> 11 row bytes
    addiu $t2, $zero, 3         ; t2 = y (3..13)
    addiu $t3, $zero, 14        ; end y (exclusive)

    ; Row base offset in buffer = y * stride (start at 3 * stride)
    sll   $t4, $s3, 1
    addu  $t4, $t4, $s3         ; t4 = 3 * stride

@@row_loop:
    lbu   $t5, 0($t1)           ; t5 = row bits (MSB-aligned, bit 7 = col 0)
    addiu $t1, $t1, 1
    beqz  $t5, @@next_row
    move  $t6, $zero            ; t6 = col (0..ink_w-1)

@@col_loop:
    andi  $v0, $t5, 0x80
    beqz  $v0, @@next_col
    addu  $t7, $s1, $t6         ; t7 = px = pen_x + col

    ; Plot shadow at (px + 1, y + 1) if px+1 < max_w_px and pixel == 0
    addiu $t8, $t7, 1
    sltu  $v0, $t8, $s2
    beqz  $v0, @@plot_fg
    addu  $t9, $t4, $s3         ; (y+1) * stride
    srl   $v0, $t8, 1
    addu  $t9, $t9, $v0
    addu  $t9, $s4, $t9         ; byte ptr for shadow
    lbu   $v1, 0($t9)
    andi  $v0, $t8, 1
    bnez  $v0, @@sh_hi
    nop
    ; low nibble
    andi  $v0, $v1, 0x0F
    bnez  $v0, @@plot_fg
    ori   $v1, $v1, 0x0E
    b     @@plot_fg
    sb    $v1, 0($t9)
@@sh_hi:
    andi  $v0, $v1, 0xF0
    bnez  $v0, @@plot_fg
    ori   $v1, $v1, 0xE0
    sb    $v1, 0($t9)

@@plot_fg:
    sltu  $v0, $t7, $s2
    beqz  $v0, @@next_col
    srl   $v0, $t7, 1
    addu  $t9, $t4, $v0
    addu  $t9, $s4, $t9         ; byte ptr for fg
    lbu   $v1, 0($t9)
    andi  $v0, $t7, 1
    bnez  $v0, @@fg_hi
    nop
    ori   $v1, $v1, 0x0F
    b     @@next_col
    sb    $v1, 0($t9)
@@fg_hi:
    ori   $v1, $v1, 0xF0
    sb    $v1, 0($t9)

@@next_col:
    addiu $t6, $t6, 1
    bne   $t6, $s6, @@col_loop
    sll   $t5, $t5, 1

@@next_row:
    addiu $t2, $t2, 1
    bne   $t2, $t3, @@row_loop
    addu  $t4, $t4, $s3

    ; pen_x += ink_w + 1
    addu  $s1, $s1, $s6
    b     @@char_loop
    addiu $s1, $s1, 1

@@space:
    b     @@char_loop
    addiu $s1, $s1, 3

@@done_draw:
    ; Upload strip to VRAM via LoadImage(&rect, buf) + DrawSync(0)
    addiu $a0, $sp, 0x10
    jal   0x80095EE0
    addiu $a1, $sp, 0x18
    jal   0x80095C34
    move  $a0, $zero

    ; Return width_px rounded up to even, clamped to [8, max_w_px]
    addiu $v0, $s1, 1
    andi  $v0, $v0, 0xFFFE
    sltiu $v1, $v0, 8
    beqz  $v1, @@chk_max
    nop
    addiu $v0, $zero, 8
@@chk_max:
    sltu  $v1, $s2, $v0
    beqz  $v1, @@ret
    nop
    move  $v0, $s2
@@ret:
    lw    $s0, 0x298($sp)
    lw    $s1, 0x29C($sp)
    lw    $s2, 0x2A0($sp)
    lw    $s3, 0x2A4($sp)
    lw    $s4, 0x2A8($sp)
    lw    $s5, 0x2AC($sp)
    lw    $ra, 0x2B4($sp)
    lw    $s6, 0x2B0($sp)
    jr    $ra
    addiu $sp, $sp, 0x2B8

; ---------------------------------------------------------------------------
; sprite_f000_hook: replaces 0x800183E4..0x800183EB.
; Live: $s0, $s1 (POLY_FT4*), $s2 (sid = 0xF0xx), $s6 (slot*), $fp (slot index).
; ---------------------------------------------------------------------------
sprite_f000_hook:
    la    $t0, CACHE_STATE
    lh    $t1, 0($t0)           ; skip_slot
    nop
    bne   $fp, $t1, @@chk_mark
    nop
    ; This slot is the id_lo byte following a marker -> draw blank space (0xF000)
    addiu $v0, $zero, -1
    sh    $v0, 0($t0)
    ori   $s2, $zero, 0xF000
    j     @@orig_f000
    nop

@@chk_mark:
    andi  $v0, $s2, 0xFF
    jal   decode_marker
    nop
    bltz  $v0, @@orig_f000
    nop

    ; Marker hit! v0 = page (0..2). Set skip_slot = $fp + 1.
    la    $t0, CACHE_STATE
    addiu $t1, $fp, 1
    sh    $t1, 0($t0)

    ; Skip off-screen slots (y < -16 or y >= 256 -> (y + 256) >= 4352 in fixed << 4)
    lh    $t2, 8($s6)
    nop
    addiu $t2, $t2, 256
    sltiu $t2, $t2, 4352
    bnez  $t2, @@visible
    nop
    ori   $s2, $zero, 0xF000
    j     @@orig_f000
    nop

@@visible:
    ; Read id_lo from next sprite slot: 0x0C + 0x18 = 0x24($s6)
    lhu   $t1, 0x24($s6)
    sll   $a0, $v0, 8
    andi  $t1, $t1, 0xFF
    or    $a0, $a0, $t1         ; a0 = str_id

    ; Search 16-slot cache for str_id
    la    $t2, CACHE_SLOTS
    move  $t3, $zero            ; slot index 0..15
@@find_slot:
    lhu   $t4, 0($t2)
    nop
    beq   $t4, $a0, @@cache_hit
    nop
    addiu $t3, $t3, 1
    sltiu $v0, $t3, NUM_SLOTS
    bnez  $v0, @@find_slot
    addiu $t2, $t2, 4

    ; Cache miss: allocate next_slot = (next_slot + 1) & 15
    la    $t0, CACHE_STATE
    lbu   $t3, 3($t0)
    nop
    addiu $v0, $t3, 1
    andi  $v0, $v0, (NUM_SLOTS - 1)
    sb    $v0, 3($t0)

    ; Save str_id and slot index across render_strip
    addiu $sp, $sp, -16
    sw    $a0, 0($sp)
    sw    $t3, 4($sp)

    la    $t4, slot_tbl
    sll   $v0, $t3, 3           ; * 8
    addu  $t4, $t4, $v0
    lhu   $a1, 4($t4)           ; vram_x
    lhu   $a2, 6($t4)           ; vram_y
    jal   render_strip
    addiu $a3, $zero, 80        ; max_w_px = 80

    lw    $a0, 0($sp)
    lw    $t3, 4($sp)
    addiu $sp, $sp, 16

    ; Record cache[t3] = { str_id, width_px }
    la    $t2, CACHE_SLOTS
    sll   $t4, $t3, 2
    addu  $t2, $t2, $t4
    sh    $a0, 0($t2)
    sb    $v0, 2($t2)

@@cache_hit:
    ; t2 -> cache[t3], t3 = slot index
    lbu   $v0, 2($t2)           ; width_px (even, 8..80)
    la    $t4, slot_tbl
    sll   $t5, $t3, 3
    addu  $t4, $t4, $t5
    lhu   $t6, 0($t4)           ; tpage
    lhu   $s7, 2($t4)           ; (u << 8) | v
    sh    $t6, 0x16($s1)        ; packet->tpage
    sll   $s2, $v0, 8
    ori   $s2, $s2, 15          ; s2 = (width_px << 8) | 15 (v=240+15=255 avoids 8-bit UV wrap!)

    ; Mark shift_flag = 1 so sprite_shift_hook keeps left edge at x - 4
    la    $t0, CACHE_STATE
    addiu $v1, $zero, 1
    sb    $v1, 2($t0)

    j     0x80018440            ; sets clut = 0x7F4B and continues POLY_FT4 setup
    nop

@@orig_f000:
    lui   $v1, 0x0842
    ori   $v1, $v1, 0x1085
    j     0x800183EC
    andi  $a0, $s2, 0xFFF

; ---------------------------------------------------------------------------
; sprite_shift_hook: called via jal from 0x80018584.
; Live: $a0 (flags), $a3 (half_w), $t0 (half_h), $t1 (w_adj), $s5 (screen_x), $s6 (slot*).
; MUST preserve $t0 and $t1! Only $v0 and $v1 are scratch here.
; ---------------------------------------------------------------------------
sprite_shift_hook:
    lui   $v1, 0x801D
    lbu   $v0, 0x3702($v1)
    nop
    beqz  $v0, @@normal_align
    nop
    sb    $zero, 0x3702($v1)
    lbu   $v1, 0xA($s6)         ; xscale (0x10 = 1:1 -> half of 8px = xscale >> 2)
    nop
    srl   $v1, $v1, 2
    subu  $v1, $a3, $v1         ; half_w - orig_half_w
    jr    $ra
    addu  $s5, $s5, $v1
@@normal_align:
    andi  $v0, $a0, 0x400
    beqz  $v0, @@no_shift
    nop
    addu  $s5, $s5, $a3
@@no_shift:
    jr    $ra
    nop

; ---------------------------------------------------------------------------
; moveimage_npc (0x80030F3C) and moveimage_cat (0x80031054)
; Both iterate $s0 (0..count*8-1), $s1 (byte ptr), VRAM (0x3C0 + col*2, 160 + row*16).
; ---------------------------------------------------------------------------
moveimage_npc:
    andi  $v0, $s0, 7
    bnez  $v0, @@npc_orig
    lbu   $a0, 0($s1)
    nop
    move  $v0, $a0
    jal   decode_marker
    nop
    bltz  $v0, @@npc_orig
    nop
    lbu   $t0, 1($s1)
    sll   $a0, $v0, 8
    or    $a0, $a0, $t0         ; str_id
    andi  $a1, $s0, 0x1F
    sll   $a1, $a1, 1
    addiu $a1, $a1, 0x3C0
    srl   $a2, $s0, 5
    sll   $a2, $a2, 4
    addiu $a2, $a2, 160
    jal   render_strip
    addiu $a3, $zero, 64
    addiu $s1, $s1, 8
    j     0x80030FA4
    addiu $s0, $s0, 8
@@npc_orig:
    lbu   $a0, 0($s1)
    lui   $v1, 0x0842
    j     0x80030F44
    ori   $v1, $v1, 0x1085

moveimage_cat:
    andi  $v0, $s0, 7
    bnez  $v0, @@cat_orig
    lbu   $a0, 0($s1)
    nop
    move  $v0, $a0
    jal   decode_marker
    nop
    bltz  $v0, @@cat_orig
    nop
    lbu   $t0, 1($s1)
    sll   $a0, $v0, 8
    or    $a0, $a0, $t0
    andi  $a1, $s0, 0x1F
    sll   $a1, $a1, 1
    addiu $a1, $a1, 0x3C0
    srl   $a2, $s0, 5
    sll   $a2, $a2, 4
    addiu $a2, $a2, 160
    jal   render_strip
    addiu $a3, $zero, 64
    addiu $s1, $s1, 8
    j     0x800310B8            ; 0x800310C0 adds 1 -> total +8
    addiu $s0, $s0, 7
@@cat_orig:
    lbu   $a0, 0($s1)
    lui   $v1, 0x0842
    j     0x8003105C
    ori   $v1, $v1, 0x1085

; ---------------------------------------------------------------------------
; moveimage_teams1 (0x80031760) -> VRAM (0x300, 0x00), loop end 0x8003181C
; moveimage_teams2 (0x80031908) -> VRAM (0x1C0, 0x80), loop end 0x800319C8
; On entry: $v0 = $s0 << 1; bytes live at 0x10($sp + $v0) (stride 2).
; ---------------------------------------------------------------------------
moveimage_teams1:
    addu  $t7, $sp, $v0
    andi  $v1, $s0, 7
    bnez  $v1, @@t1_orig
    lbu   $a0, 0x10($t7)
    nop
    move  $v0, $a0
    jal   decode_marker
    nop
    bltz  $v0, @@t1_orig
    nop
    lbu   $t0, 0x12($t7)
    sll   $a0, $v0, 8
    or    $a0, $a0, $t0
    andi  $a1, $s0, 0x1F
    sll   $a1, $a1, 1
    addiu $a1, $a1, 0x300
    srl   $a2, $s0, 5
    sll   $a2, $a2, 4
    jal   render_strip
    addiu $a3, $zero, 64
    j     0x8003181C
    addiu $s0, $s0, 7
@@t1_orig:
    lbu   $a0, 0x10($t7)
    lui   $v1, 0x0842
    j     0x80031768
    nop

moveimage_teams2:
    addu  $t7, $sp, $v0
    andi  $v1, $s0, 7
    bnez  $v1, @@t2_orig
    lbu   $a0, 0x10($t7)
    nop
    move  $v0, $a0
    jal   decode_marker
    nop
    bltz  $v0, @@t2_orig
    nop
    lbu   $t0, 0x12($t7)
    sll   $a0, $v0, 8
    or    $a0, $a0, $t0
    andi  $a1, $s0, 0x1F
    sll   $a1, $a1, 1
    addiu $a1, $a1, 0x1C0
    srl   $a2, $s0, 5
    sll   $a2, $a2, 4
    addiu $a2, $a2, 0x80
    jal   render_strip
    addiu $a3, $zero, 64
    j     0x800319C8
    addiu $s0, $s0, 7
@@t2_orig:
    lbu   $a0, 0x10($t7)
    lui   $v1, 0x0842
    j     0x80031910
    nop

; ---------------------------------------------------------------------------
; cal_char_hook: called from 0x80023BB0 (calendar event text loop).
; Maps 0x01->0xF133 (','), 0x02->0xF134 ("'"), 0x03->0xF135 ('"'), else $a3 + $v0.
; Preserves $v1, $a0..$a3, $s1! Only $t0, $t1 are scratch.
; ---------------------------------------------------------------------------
cal_char_hook:
    addiu $t0, $v0, -1
    sltiu $t1, $t0, 3
    beqz  $t1, @@cal_norm
    nop
    ori   $v0, $zero, 0xF133
    jr    $ra
    addu  $v0, $v0, $t0
@@cal_norm:
    jr    $ra
    addu  $v0, $v0, $a3

.align 4
slot_tbl:
    .incbin "build/strips_slots.bin"
font_tbl:
    .incbin "build/strips_font.bin"
.align 2
str_offs:
    .incbin "build/strips_offs.bin"
str_pool:
    .incbin "build/strips_pool.bin"

.if . > CACHE_STATE
    .error "engine_ram.bin overflowed into CACHE_STATE (0x801D3700)"
.endif
.close
