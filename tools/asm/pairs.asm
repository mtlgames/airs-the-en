; SLPS-01916. Both callers have put the native-endian cell in s0.
.psx
.open "build/marker.exe", 0x8000F800
.org 0x8001AF34
    jal lookup
    move a0, s0

; Card manager title only. The writer synthesizes "month + の月" after
; copying the title. Keep the same three cells for space, month number, slash.
.org 0x80038470
.area 0x50,0
    addiu v0, v0, 0x50
    addiu v1, zero, 0x81
    sb v1, 0x26(s0)
    sb v1, 0x2a(s0)
    sb v0, 0x29(s0)
    addiu v0, zero, 0x82
    sb v0, 0x28(s0)
    addiu v0, zero, 0x5e
    sb v0, 0x2b(s0)
    addiu v1, zero, 0x40
.endarea

.org 0x800BB054
.area 2160
lookup:
    ; A normal Shift-JIS word, name glyph or custom symbol still uses the BIOS.
    srl t0, a0, 8
    andi t1, a0, 255
    addiu t0, t0, -32
    addiu t1, t1, -32
    sltiu t2, t0, 95
    sltiu t3, t1, 95
    and t2, t2, t3
    bnez t2, pair
    sll t0, t0, 4
    j 0x8009A088
    nop
pair:
    la t2, glyphs
    sll t1, t1, 4
    addu t0, t0, t2
    addu t1, t1, t2
    la v0, rows
    move t2, v0
    addiu t3, v0, 30
row:
    lbu t4, 0(t0)
    lbu t5, 0(t1)
    sb t4, 0(t2)
    sb t5, 1(t2)
    addiu t0, t0, 1
    addiu t1, t1, 1
    addiu t2, t2, 2
    bne t2, t3, row
    nop
    jr ra
    nop
rows:
    .fill 32
glyphs:
    .incbin "build/ascii.bin"
.endarea
.close
