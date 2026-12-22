; Name entry (state 25): 28 one-letter slots (8 last, 8 first, 12 nickname) instead of 14 two-byte ones, letters picked
; from the grid tools/insert.py writes (FILES.FAD[19] entry 45). The kanji pages are gone; their code space holds the
; helpers. Included by engine.asm; docs/re/engine.md explains the slot layout.

NE_CURSOR  equ 0x800BD3E8      ; cursor object: +0x70 field, +0x76 "changed"
BUF_LAST   equ 0x800A6148
BUF_FIRST  equ 0x800A6154
BUF_FULL   equ 0x800A6160
SLOTS      equ 28
NAME_PX    equ 71                  ; widest last or first name, and nickname: font.NAME_PX (tests/test_insert.py compares)
NICK_PX    equ 96

; both tabs open the letter grid
.org 0x800611B4
    nop
.org 0x800611C4
    b       0x800611E4

; the grid is one page: 105 cells, no scrolling
.org 0x80061858
    li      v0, 105

; last slot
.org 0x80061F58
    sltiu   v0, v0, SLOTS - 1
.org 0x80062424
    sltiu   v0, v1, SLOTS - 1

; ---- helpers, in the kanji page's drawing code (its state 4 is never entered now) ----
.org 0x800613C8
.area 0x80061578 - ., 0
; a0 = slot -> v0 field 0..2, v1 address of its byte, a2 position in the field, a1 x in pixels from slot 0
name_pos:
    move    a2, a0
    li      v0, 0
    li      a3, 0
    li      v1, BUF_LAST
    sltiu   a1, a2, 8
    bnez    a1, @@measure
    nop
    addiu   a2, a2, -8
    li      v0, 1
    li      a3, 0x48
    li      v1, BUF_FIRST
    sltiu   a1, a2, 8
    bnez    a1, @@measure
    nop
    addiu   a2, a2, -8
    li      v0, 2
    li      a3, 0x90
    li      v1, BUF_FULL
@@measure:
    move    a1, a3
    move    t1, a2
    li      t0, WIDTHS
@@loop:
    beqz    t1, @@end
    nop
    lbu     t2, 0(v1)
    addiu   v1, v1, 1
    addu    t2, t2, t0
    lbu     t2, 0(t2)
    addiu   t1, t1, -1
    b       @@loop
    addu    a1, a1, t2
@@end:
    jr      ra
    nop

; a0, a1 = the grid cell's two Shift-JIS bytes -> v0 ASCII; keeps v1
to_ascii:
    li      t0, 0x82
    beq     a0, t0, @@alnum
    sltiu   t1, a1, 0x80
    li      t0, @@symbols
@@find:
    lbu     t1, 0(t0)
    lbu     v0, 1(t0)
    beqz    t1, @@end               ; anything else is a space
    nop
    bne     t1, a1, @@find
    addiu   t0, t0, 2
@@end:
    jr      ra
    nop
@@alnum:
    bnez    t1, @@end
    addiu   v0, a1, -0x1F           ; 0-9, A-Z
    jr      ra
    addiu   v0, a1, -0x20           ; a-z
@@symbols:
    .byte 0x7C, "-", 0x44, ".", 0x49, "!", 0x48, "?", 0x95, "&", 0, " "
    .align 4

; draw string a2 centred in the 48 px that start at x = a0; the other arguments pass through (text_px leaves t2, t7-t9)
phone_name:
    lui     t8, 0x8003
    b       centre_name
    ori     t8, t8, 0xAA94
pose_name:
    li      t8, 0x8003AC90
centre_name:
    move    t7, ra
    move    t9, a1
    move    t2, a0
    jal     text_px
    move    a0, a2
    srl     v0, v0, 1
    addiu   a0, t2, 24
    subu    a0, a0, v0
    move    a1, t9
    jr      t8
    move    ra, t7

plate_names:                        ; for text_px in engine.asm, in the order of codes 0C-0E
    .word NAME_FIRST, 8, NAME_LAST, 8, NAME_FULL, 12
.endarea

; ---- cursor position ----
.org 0x80062038
    nop
.org 0x80062040
.area 0x800620D4 - ., 0
    lui     a1, hi(TASK)
    lw      a1, lo(TASK)(a1)
    nop
    lhu     a0, 0x6C(a1)
    jal     name_pos
    sh      a0, 0x70(a1)
    lw      v1, 0x10(s1)
    lui     a0, hi(TASK)
    lhu     t0, 0x6A(v1)            ; a name is being redrawn: its field must stay until that is done, or the letter
    lw      a0, lo(TASK)(a0)        ; that fills a name erases it and draws the next name twice
    bnez    t0, @@redrawing
    sll     a1, a1, 16
    sh      v0, 0x70(v1)
@@redrawing:
    lui     v1, 0x30
    addu    a1, a1, v1
    b       0x800620D4
    sw      a1, 0x1C(a0)
.endarea

; ---- put the picked letter in the slot; empty slots before it become spaces ----
.org 0x80062318
.area 0x80062410 - ., 0
    lui     a0, hi(TASK)
    lw      a0, lo(TASK)(a0)
    nop
    lhu     a0, 0x6C(a0)
    jal     name_pos
    nop
    subu    a3, v1, a2
    li      t0, 0x20
@@fill:
    beq     a3, v1, @@put
    nop
    lbu     t1, 0(a3)
    nop
    bnez    t1, @@skip
    nop
    sb      t0, 0(a3)
@@skip:
    b       @@fill
    addiu   a3, a3, 1
@@put:
    move    t4, v0                  ; field
    lbu     a0, 0x48C(gp)
    lbu     a1, 0x48D(gp)
    jal     to_ascii
    subu    t5, v1, a2              ; first letter of the field
    lbu     t6, 0(v1)
    sb      v0, 0(v1)
    sltiu   t0, t4, 2
    bnez    t0, @@sum
    li      t7, NAME_PX
    li      t7, NICK_PX
@@sum:                              ; a name too wide for its places on screen doesn't take the letter
    lbu     t1, 0(t5)
    li      t0, WIDTHS
    beqz    t1, @@fits
    addu    t1, t1, t0
    lbu     t1, 0(t1)
    addiu   t5, t5, 1
    b       @@sum
    subu    t7, t7, t1
@@fits:
    bgez    t7, 0x80062410
    nop
    b       0x80062434              ; past the step to the next slot
    sb      t6, 0(v1)
.endarea

; ---- erase the slot: end of the name, or a space inside it ----
.org 0x80062450
.area 0x80062544 - ., 0
    lui     a0, hi(TASK)
    lw      a0, lo(TASK)(a0)
    nop
    lhu     a0, 0x6C(a0)
    jal     name_pos
    nop
    lbu     a0, 1(v1)
    nop
    beqz    a0, @@store
    li      a1, 0
    li      a1, 0x20
@@store:
    b       0x80062544
    sb      a1, 0(v1)
.endarea

; ---- confirm: trim each name, refuse an empty one, store the bytes ----
.org 0x80062F68
.area 0x800631D0 - ., 0
    li      s1, name_fields
    li      s2, 3
@@field:
    lw      t0, 0(s1)               ; entry buffer
    lw      t1, 4(s1)               ; stored name
    lw      t2, 8(s1)               ; length
    addiu   s1, s1, 12
    addu    t3, t0, t2
    li      t4, 0x20
@@trim:
    beq     t3, t0, @@empty
    lbu     v0, -1(t3)
    addiu   t3, t3, -1
    beqz    v0, @@trim
    nop
    beq     v0, t4, @@trim
    nop
    addiu   t3, t3, 1               ; end of the trimmed name
@@copy:
    sltu    v1, t0, t3
    beqz    v1, @@pad
    li      v0, 0
    lbu     v0, 0(t0)
@@pad:
    addiu   t0, t0, 1
    sb      v0, 0(t1)
    addiu   t2, t2, -1
    bnez    t2, @@copy
    addiu   t1, t1, 1
    addiu   s2, s2, -1
    bnez    s2, @@field
    li      a0, 2
    jal     0x8003F038
    li      a1, 0xC
    li      v0, 0x24
    lui     at, hi(0x800ABCD6)
    b       0x800631D0
    sh      v0, lo(0x800ABCD6)(at)
@@empty:
    lui     v1, hi(TASK)
    lw      v1, lo(TASK)(v1)
    li      v0, 4
    b       0x800631F0
    sh      v0, 0x6A(v1)
name_fields:
    .word BUF_LAST, NAME_LAST, 8, BUF_FIRST, NAME_FIRST, 8, BUF_FULL, NAME_FULL, 12

; sprintf(a0, a1, day, a3) with st, nd, rd or th behind the day: one or two Shift-JIS digits (82 4F+n) in the work buffer
; at 0x80180000, which only this line uses
day_ordinal:
    lbu     t0, 2(a2)               ; second digit?
    lbu     t1, 1(a2)
    move    t2, a2
    beqz    t0, @@units
    li      t3, 6                   ; "th"
    addiu   t2, a2, 2
    li      t0, 0x50
    beq     t1, t0, @@suffix        ; 10th..19th
    lbu     t1, 3(a2)
    nop
@@units:
    addiu   t1, t1, -0x50           ; 1, 2, 3 -> 0, 1, 2
    sltiu   t0, t1, 3
    beqz    t0, @@suffix
    nop
    sll     t3, t1, 1
@@suffix:
    li      t0, ordinals
    addu    t0, t0, t3
    lbu     t1, 0(t0)
    lbu     t3, 1(t0)
    sb      t1, 2(t2)
    sb      t3, 3(t2)
    j       0x8006FB20              ; sprintf
    sb      zero, 4(t2)
ordinals:
    .ascii "stndrdth"
.endarea

; ---- load a save: s1 = save block, names at +0xA (28 bytes in a row, as in name_fields) ----
; A save made on the Japanese disc holds glyph numbers, which ASCII can't stand for: any name that isn't printable text
; up to its zero padding puts the default names in all three fields.
.org 0x8004BB14
.area 0x8004BBC4 - ., 0
load_names:
    sw      ra, 0x18(sp)
    sw      s0, 0x10(sp)
    addiu   t0, s1, 0xA
@@all:
    li      t1, name_fields
@@field:
    lw      t2, 4(t1)               ; stored name
    lw      t3, 8(t1)               ; length
    lbu     v0, 0(t0)
    li      v1, 1                   ; byte before this one
    beqz    v0, @@japanese          ; never empty
    addiu   t1, t1, 12
@@byte:
    lbu     v0, 0(t0)
    addiu   t0, t0, 1
    beqz    v0, @@store
    addiu   a0, v0, -0x20
    beqz    v1, @@japanese          ; text after the end
    sltiu   a0, a0, 0x5F
    beqz    a0, @@japanese
    nop
@@store:
    sb      v0, 0(t2)
    move    v1, v0
    addiu   t3, t3, -1
    bnez    t3, @@byte
    addiu   t2, t2, 1
    li      a0, -1
    li      v0, name_fields + 36
    bne     t1, v0, @@field
    sh      a0, 0(t2)               ; the original's end mark
    b       0x8004BBC4
    nop
@@japanese:
    li      t0, default_names
    b       @@all
    nop
default_names:                      ; as script/slps_015_49.json has them (tests/test_build.py compares)
    .ascii  "Dota", 0, 0, 0, 0, "Genki", 0, 0, 0, "Genki-kun", 0, 0, 0
.endarea

; ---- save list: the slot's name, 8 bytes at +1 of the save header ----
; The Japanese disc wrote Shift-JIS there, and the glyphs of many kanji are gone: show the name load_names will give.
.org 0x8005210C
.area 0x80052160 - ., 0
    lw      a1, 0x4BC(gp)           ; save header
    li      s0, 0x800D4DC8          ; label text
    lbu     v0, 1(a1)
    addiu   a1, a1, 1
    sltiu   v0, v0, 0x80
    bnez    v0, @@copy
    nop
    li      a1, default_names
@@copy:
    sw      zero, 0(s0)
    sw      zero, 4(s0)
    sh      zero, 8(s0)
    move    a0, s0
    jal     0x8006F0A0              ; strncpy
    li      a2, 8
    b       0x80052160
    nop
.endarea
.org 0x80052160
    li      a0, 0xCC - 4           ; x: the widest name still ends inside the bar

; ---- save header: the name is text already, not glyph numbers ----
.org 0x80051268
    move    a0, v0
    nop
    nop
