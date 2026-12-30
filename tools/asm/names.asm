; SLPS-01916. The craft's default name, built each time a name entry opens (80043CD8).
; The original copies the hero's first four letters in front of the J and r of its table entry: TigaJr in English.
; Here: hero's name, a blank if there is room, and the Jr glyph. The default hero gets pair glyphs (Tigaro Jr).
; tools/names.py passes the glyphs GLYPH_TI GLYPH_GA GLYPH_RO GLYPH_JR.
.psx
.open "build/names.exe", 0x8000F800
.org 0x80043D2C
.area 0x28, 0
    jal craft_name
    addiu s1, zero, 4       ; the copy loop left it at 4
.endarea

.org 0x800BB700             ; behind the letters of pairs.asm
.area 0x100
craft_name:
    la t0, 0x800E2560       ; hero's glyphs, a halfword each
    la t1, 0x800A71FC       ; the default hero's
    la t2, 0x800A720E       ; the craft's default
    move t3, zero
    move t4, zero           ; length of the name without the blanks behind it
    move t5, zero           ; differences from the default
scan:
    lbu t6, 0(t0)
    lbu t7, 0(t1)
    addiu t3, t3, 1
    beqz t6, blank
    xor t7, t6, t7
    move t4, t3
blank:
    or t5, t5, t7
    addiu t0, t0, 2
    slti t8, t3, 6
    bnez t8, scan
    addiu t1, t1, 1
    la t0, 0x800E2560
    addiu t1, zero, 2       ; step between source letters
    move t3, zero
    bnez t5, typed
    nop
    la t0, tigaro
    addiu t1, zero, 1
    b cell
    addiu t4, zero, 3
typed:
    slti t8, t4, 6
    bnez t8, cell
    nop
    addiu t4, zero, 5
cell:
    slti t9, t4, 5
    addu t9, t9, t4         ; where Jr goes
letter:
    addiu t6, zero, GLYPH_JR
    beq t3, t9, store
    nop
    move t6, zero
    slt t8, t3, t4
    beqz t8, store
    nop
    lbu t6, 0(t0)
    nop
store:
    sb t6, 0(t2)
    addu t0, t0, t1
    addiu t3, t3, 1
    slti t8, t3, 6
    bnez t8, letter
    addiu t2, t2, 1
    jr ra
    nop
tigaro:
    .db GLYPH_TI, GLYPH_GA, GLYPH_RO, 0
.endarea
.close
