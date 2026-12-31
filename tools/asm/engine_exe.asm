; SLPS-01916 Phase 7 EXE hooks:
;  1) LZSS 1,744-byte split preset dictionary: 352 B in Cave 1 + 1,392 B at 0x800AD378..0x800AD8E7
;  2) Boot unpack of build/engine_ram.bin from entry[1]+0x20E00 (0x80198E00) to 0x801D1000 + FlushCache
;  3) Narrow-strip hooks on 0x800183E4 (0xF000 sprites), 0x80018584 (left-align shift),
;     0x80030F3C (NPC), 0x80031054 (categories), 0x80031760/0x80031908 (teams), 0x80034B2C (FMV reset)
.psx
.open "build/engine.exe", 0x8000F800

DICT1_LEN   equ 352
DICT2_ADDR  equ 0x800AD438
DICT2_LEN   equ 1200
RING_START1 equ (4096 - DICT1_LEN - DICT2_LEN)  ; 2544 = 0x09F0
RING_START2 equ (4096 - DICT2_LEN)              ; 2896 = 0x0B50
RAM_ENGINE  equ 0x801D1000

; 1) LZSS decompressor init hook (0x80015E40..0x80015E47)
.org 0x80015E40
    j     lzss_init
    addiu $sp, $sp, -0x1000

; 2) Boot unpack hook (0x80015A64..0x80015A6B): replaces `jal 0x80033F68`
.org 0x80015A64
    jal   boot_unpack
    addiu $a2, $zero, 0x4000

; 3) 0xF000 sprite hook (0x800183E4..0x800183EB)
.org 0x800183E4
    j     (RAM_ENGINE + 0x00)
    nop

; 4) Sprite left-align shift hook (0x80018584..0x80018593)
.org 0x80018584
    jal   (RAM_ENGINE + 0x08)
    nop
    andi  $v0, $a0, 0x200
    nop

; 5) MoveImage hooks for NPC, categories, teams1, teams2
.org 0x80030F3C
    j     (RAM_ENGINE + 0x10)
    nop

.org 0x80031054
    j     (RAM_ENGINE + 0x18)
    nop

.org 0x80031760
    j     (RAM_ENGINE + 0x20)
    nop

.org 0x80031908
    j     (RAM_ENGINE + 0x28)
    nop

; 6) FMV VRAM clear hook (0x80034B2C..0x80034B33)
.org 0x80034B2C
    jal   (RAM_ENGINE + 0x30)
    addiu $a3, $zero, 0x1E0

; 7) Calendar event description punctuation hook (0x80023BB0..0x80023BB7)
.org 0x80023BB0
    jal   (RAM_ENGINE + 0x40)
    addiu $a0, $a0, 1

; 8) Sky continent landing prompt option 2 ("Don't land", 0x8005331C..0x80053323)
.org 0x8005331C
    j     land_opt2
    nop

; Verified free EXE cave 1: 0x800A3588..0x800A3757 (464 B)
.org 0x800A3588
.area 464
lzss_init:
    la    $t0, dict_part1
    addiu $t1, $sp, RING_START1
    addiu $t2, $sp, RING_START2
    addiu $v0, $sp, 4096
@@copy:
    lw    $t3, 0($t0)
    lw    $t4, 4($t0)
    lw    $t5, 8($t0)
    lw    $t6, 12($t0)
    sw    $t3, 0($t1)
    sw    $t4, 4($t1)
    sw    $t5, 8($t1)
    addiu $t0, $t0, 16
    addiu $t1, $t1, 16
    bne   $t1, $t2, @@copy
    sw    $t6, -4($t1)
    la    $t0, DICT2_ADDR
    bne   $t2, $v0, @@copy
    move  $t2, $v0
    addiu $t4, $zero, 1
    j     0x80015E48
    addiu $t6, $zero, 2

.align 4
dict_part1:
    .incbin "build/dict_part1.bin"
.endarea

; Verified free EXE cave 2 tail (after names.asm at 0x800BB700..0x800BB7FF): 0x800BB800..0x800BB8C3 (196 B)
.org 0x800BB800
.area 196
boot_unpack:
    addiu $sp, $sp, -16
    sw    $ra, 12($sp)
    jal   0x80033F68            ; original news memcpy(entry1+83, 0x801CD000, 0x4000)
    nop
    la    $a0, 0x80198E00       ; entry[1]+0x20E00 (compressed engine_ram.bin, after status texture)
    la    $a1, RAM_ENGINE       ; 0x801D1000
    jal   0x80015E40            ; LZSS decompress
    nop
    jal   0x8009B2A8            ; FlushCache()
    nop
    jal   (RAM_ENGINE + 0x38)   ; cache_clear()
    nop
    lw    $ra, 12($sp)
    nop
    jr    $ra
    addiu $sp, $sp, 16

land_opt2:
    addiu $a0, $zero, 0x40      ; u0 = 64 (status.png x=320)
    addiu $v1, $zero, 0x70      ; u1 = 112 (w=48 -> x=368)
    sb    $a0, -0x16($s0)
    sb    $v1, -0x0E($s0)
    sb    $a0, -0x06($s0)
    sb    $v1,  0x02($s0)
    sb    $zero, -0x15($s0)     ; v0 = 0
    sb    $zero, -0x0D($s0)     ; v1 = 0
    addiu $v0, $zero, 0x10      ; v2 = v3 = 16
    sb    $v0, -0x05($s0)
    sb    $v0,  0x03($s0)
    addiu $t2, $zero, 0x30      ; x0 = 48
    addiu $v1, $zero, 0x60      ; x1 = 96 (48 + 48)
    addiu $v0, $zero, 0x46      ; y0 = 70
    sh    $t2, -0x1A($s0)
    sh    $v0, -0x18($s0)
    sh    $v1, -0x12($s0)
    sh    $v0, -0x10($s0)
    addiu $v0, $zero, 0x56      ; y2 = y3 = 86 (y3 stored at 0x800534C0)
    sh    $t2, -0x0A($s0)
    sh    $v0, -0x08($s0)
    j     0x800534C0
    sh    $v1, -0x02($s0)
.endarea
.close
