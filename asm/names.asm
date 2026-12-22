; Name entry (state 25): 28 one-letter slots (8 last, 8 first, 12 nickname) instead of 14 two-byte ones, letters picked
; from the grid tools/insert.py writes (FILES.FAD[19] entry 45). The kanji pages are gone; their code space holds the
; helpers. Included by engine.asm; docs/re/engine.md explains the slot layout.

NE_CURSOR  equ 0x800BD3E8      ; cursor object: +0x70 field, +0x76 "changed"
BUF_LAST   equ 0x800A6148
BUF_FIRST  equ 0x800A6154
BUF_FULL   equ 0x800A6160
SLOTS      equ 28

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
    sh      v0, 0x70(v1)
    lw      a0, lo(TASK)(a0)
    sll     a1, a1, 16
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
    lbu     a0, 0x48C(gp)
    lbu     a1, 0x48D(gp)
    jal     to_ascii
    nop
    b       0x80062410
    sb      v0, 0(v1)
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
.endarea

; ---- save header: the name is text already, not glyph numbers ----
.org 0x80051268
    move    a0, v0
    nop
    nop
