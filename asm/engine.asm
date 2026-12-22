; Text engine: 1-byte text and proportional glyphs for every text task (docs/re/engine.md).
; Assembled by tools/build.py, which passes the output path as OUT and the layout constants from tools/font.py.
.psx
.open OUT, 0x8001F800

TASK       equ 0x800ABCF4      ; running task
GLYPH_BASE equ (GLYPH_K)       ; font cell of character code 0
PEN_COL    equ 0x800ABCFE      ; inline continuation: was columns, now pixels
LINE_NO    equ 0x800ABCC6
CHOICE_N   equ 0x800ABC66
SCRIPT     equ 0x800ABD2C      ; running script: +0 base, +4 program counter
GRID_ROWS  equ 0x800D5000      ; the name-entry grid's rows on screen are copied into this 256-byte block
NAME_LAST  equ 0x800AC538    ; names are ASCII bytes now: 8 / 8 / 12 (were u16 glyph numbers: 4 / 4 / 6)
NAME_FIRST equ 0x800B5538
NAME_FULL  equ 0x800AC510

; ---- draw the next character(s) of the running text task; always returns 1 (the index is advanced here) ----
.org 0x80046E7C
.area 0x800471B4 - ., 0
draw_char:
    addiu   sp, sp, -0x28
    sw      ra, 0x24(sp)
    sw      s2, 0x20(sp)
    sw      s1, 0x1C(sp)
    sw      s0, 0x18(sp)
    lui     s0, hi(TASK)
    lw      s0, lo(TASK)(s0)
    li      s2, 1                   ; two letters per call: English has ~2x the characters
@@next:
    lhu     v1, 0x78(s0)            ; name being inserted (1 last, 2 first, 3 full)
    lhu     a1, 0x6C(s0)
    beqz    v1, @@text
    sll     v0, v1, 3
    li      a0, name_tab - 8
    addu    a0, a0, v0
    lw      v0, 0(a0)
    lw      a2, 4(a0)
    addu    v0, v0, a1
    lbu     s1, 0(v0)
    addiu   a1, a1, 1
    sh      a1, 0x6C(s0)
    beq     a1, a2, @@name_end
    lbu     v0, 1(v0)
    li      v1, 0xFF
    beqz    v0, @@name_end
    nop
    bne     v0, v1, @@ascii
    nop
@@name_end:
    b       @@ascii
    sh      zero, 0x78(s0)
@@text:
    lhu     a1, 0x6A(s0)
    lw      a0, 0x3C(s0)
    nop
    addu    a0, a0, a1
    lbu     s1, 0(a0)
    addiu   a1, a1, 1
    sltiu   v0, s1, 0xE0
    beqz    v0, @@sjis
    addiu   v0, s1, -0x81
    sltiu   v0, v0, 0x1F
    bnez    v0, @@sjis
    sltiu   v0, s1, 0x20
    beqz    v0, @@ascii
    sh      a1, 0x6A(s0)
    b       @@special
    addiu   s1, s1, 0xEA            ; 06-09 icons, 0A newline, 0C-0E names
@@sjis:
    lbu     v1, 1(a0)
    addiu   a1, a1, 1
    sh      a1, 0x6A(s0)
    addiu   v0, s1, -0x82
    bnez    v0, @@pair
    addiu   v0, v1, -0x4F
    sltiu   v0, v0, 10
    beqz    v0, @@pair
    srl     v0, a0, 8
    andi    v0, v0, 0xFFFF
    xori    v0, v0, (GRID_ROWS >> 8) & 0xFFFF
    bnez    v0, @@ascii             ; digits the game formats as 82 4F-58: draw 0-9, but the letter grid keeps its cells
    addiu   s1, v1, -0x1F
    li      s1, 0x82
@@pair:
    sll     v1, v1, 8
    or      v1, v1, s1
    sh      v1, 0x10(sp)
    jal     0x80039C74
    addiu   a0, sp, 0x10
    move    s1, v0                  ; two-byte characters keep their 16 px cell
@@special:
    addiu   v0, s1, -0xF4
    beqz    v0, @@newline
    addiu   v0, s1, -0xF6
    sltiu   v1, v0, 3
    beqz    v1, @@icon
    move    a2, s1
    li      v1, 2                   ; F6 first, F7 last, F8 full
    beqz    v0, @@set_name
    addiu   v0, v0, -1
    li      v1, 1
    beqz    v0, @@set_name
    nop
    li      v1, 3
@@set_name:
    sh      v1, 0x78(s0)
    b       @@next
    sh      zero, 0x6C(s0)
@@icon:
    b       @@draw
    li      s1, 16
@@ascii:
    li      v0, WIDTHS
    addu    v0, v0, s1
    addiu   v1, s1, -0x20
    addiu   a2, s1, GLYPH_BASE
    beqz    v1, @@advance           ; a space needs no sprite
    lbu     s1, 0(v0)
@@draw:
    lw      a0, 0x24(s0)
    lw      a1, 0x28(s0)
    jal     0x8003A378              ; glyph sprite at x, y
    nop
@@advance:
    lw      v0, 0x10(s0)            ; scale
    lw      v1, 0x24(s0)
    mult    s1, v0
    lw      a1, 0x38(s0)
    lhu     a0, 0(s0)
    mflo    v0
    addu    v1, v1, v0
    sw      v1, 0x24(s0)
    lhu     v0, 0(a1)
    lhu     v1, 0x34(a1)
    bne     v0, a0, @@again
    li      v0, 0x8000
    bne     v0, v1, @@again
    lui     a0, hi(PEN_COL)
    lhu     v0, lo(PEN_COL)(a0)
    nop
    addu    v0, v0, s1
    sh      v0, lo(PEN_COL)(a0)
@@again:
    beqz    s2, @@done
    lhu     v0, 0x78(s0)
    lhu     a1, 0x6A(s0)
    lw      a0, 0x3C(s0)
    bnez    v0, @@done
    addu    a0, a0, a1
    lbu     v0, 0(a0)
    li      s2, 0
    addiu   v0, v0, -0x20
    sltiu   v0, v0, 0x60
    bnez    v0, @@next
    nop
    b       @@done
    nop
@@newline:
    lw      v0, 0x44(s0)
    lw      v1, 0x10(s0)
    sw      v0, 0x24(s0)
    lw      v0, 0x28(s0)
    sll     v1, v1, 4
    addu    v0, v0, v1
    sw      v0, 0x28(s0)
    lw      a1, 0x38(s0)
    lhu     a0, 0(s0)
    lhu     v0, 0(a1)
    lhu     v1, 0x34(a1)
    bne     v0, a0, @@done
    li      v0, 0x8000
    bne     v0, v1, @@done
    lui     a0, hi(LINE_NO)
    lhu     v0, lo(LINE_NO)(a0)
    lui     a1, hi(PEN_COL)
    addiu   v0, v0, 1
    sh      v0, lo(LINE_NO)(a0)
    sh      zero, lo(PEN_COL)(a1)
    ; more text after the line break: end this string here, the script's 0x43 then draws the rest as a new line
    lui     a1, hi(SCRIPT)
    lw      a1, lo(SCRIPT)(a1)
    li      v1, 0x43
    lw      a1, 4(a1)
    lhu     v0, 0x6A(s0)
    lbu     a1, 3(a1)
    lw      a0, 0x3C(s0)
    bne     a1, v1, @@done
    addu    a0, a0, v0
    lbu     v1, 0(a0)
    lui     a1, hi(REST)
    beqz    v1, @@done
    nop
    sw      a0, lo(REST)(a1)
@@skip:
    addiu   a0, a0, 1
    lbu     v1, 0(a0)
    addiu   v0, v0, 1
    bnez    v1, @@skip
    nop
    sh      v0, 0x6A(s0)
@@done:
    lw      ra, 0x24(sp)
    lw      s2, 0x20(sp)
    lw      s1, 0x1C(sp)
    lw      s0, 0x18(sp)
    li      v0, 1
    jr      ra
    addiu   sp, sp, 0x28

name_tab:
    .word NAME_LAST, 8, NAME_FIRST, 8, NAME_FULL, 12

REST:                               ; what a 0x43 string has left after a line break, else 0
    .word 0
op43_string:                        ; a1 = script word, v0 = script base; returns the string to draw in a0
    lui     v1, hi(REST)
    lw      a0, lo(REST)(v1)
    nop
    bnez    a0, @@got
    sll     a1, a1, 8
    sra     a1, a1, 8               ; signed: overflow strings live below the script
    addu    a0, a1, v0
@@got:
    jr      ra
    sw      zero, lo(REST)(v1)
op43_done:                          ; v1 = script state, s0 = next word: go on only when nothing is left
    lui     v0, hi(REST)
    lw      v0, lo(REST)(v0)
    nop
    bnez    v0, @@more
    nop
    sw      s0, 4(v1)
@@more:
    jr      ra
    nop
.endarea

; ---- text task update: test one byte, not a halfword, for the terminator ----
.org 0x800471F0
    move    v0, a0                  ; sll v0, a0, 1
.org 0x800471F8
    lbu     v0, 0(v0)               ; lhu
.org 0x80047390
    move    v0, a0                  ; sllv v0, a0, v0
.org 0x80047398
    lbu     v0, 0(v0)               ; lhu

; ---- a line string that continues a line starts at PEN_COL pixels, not columns ----
.org 0x80039148
    sll     s2, v0, 0x10            ; sll s2, v0, 0x14

; ---- name plate: 0x6C = plate width in 2 px units, measured in pixels (was: characters, 16 px) ----
.org 0x80049748                     ; middle, a stretched quad: x = 28 + half the width
    sll     v0, a0, 0x10            ; sll v0, a0, 0x13
.org 0x80049754
    nop                             ; sll a0, a0, 3
.org 0x80049774                     ; right end: x = 36 + width
    sll     v0, a2, 0x11            ; sll v0, a2, 0x14
.org 0x8004952C
.area 0x80049668 - ., 0
plate_init:
    lui     v1, hi(TASK)
    lw      v1, lo(TASK)(v1)
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      a0, 0x44(v1)            ; string
    li      v0, 2
    sh      v0, 6(v1)
    li      v0, 1
    sh      v0, 8(v1)
    sh      zero, 0x70(v1)
    jal     text_px
    sh      zero, 0x74(v1)
    addiu   v0, v0, 1
    srl     v0, v0, 1
    lw      ra, 0x14(sp)
    sh      v0, 0x6C(v1)
    jr      ra
    addiu   sp, sp, 0x18

; v0 = pixels of the string at a0; keeps v1, a2, a3, t2
text_px:
    move    t0, a0
    move    t4, zero                ; pixels
    li      t1, WIDTHS
    li      t3, 0xFF
@@next:
    lbu     a0, 0(t0)
    addiu   t0, t0, 1
    beqz    a0, @@done
    sltiu   v0, a0, 0xE0
    beqz    v0, @@wide
    addiu   v0, a0, -0x81
    sltiu   v0, v0, 0x1F
    bnez    v0, @@wide
    addiu   v0, a0, -0x0C
    sltiu   a1, v0, 3
    bnez    a1, @@name
    sltiu   a1, a0, 0x20
    bnez    a1, @@icon
    addu    v0, t1, a0
    lbu     v0, 0(v0)
    b       @@next
    addu    t4, t4, v0
@@wide:
    lbu     a1, 0(t0)
    sll     a0, a0, 8
    addiu   t0, t0, 1
    or      a1, a1, a0
    li      a0, 0x8197              ; two-byte name codes, as draw_char expands them
    beq     a1, a0, @@name
    li      v0, 0
    li      a0, 0x818F
    beq     a1, a0, @@name
    li      v0, 1
    li      a0, 0x8184
    beq     a1, a0, @@name
    li      v0, 2
@@icon:
    b       @@next
    addiu   t4, t4, 16
@@name:
    sll     v0, v0, 3
    li      a1, plate_names
    addu    a1, a1, v0
    lw      t5, 0(a1)
    lw      t6, 4(a1)
@@name_next:
    lbu     v0, 0(t5)
    addiu   t5, t5, 1
    beqz    v0, @@next
    addiu   t6, t6, -1
    beq     v0, t3, @@next
    addu    v0, t1, v0
    lbu     v0, 0(v0)
    bnez    t6, @@name_next
    addu    t4, t4, v0
    b       @@next
    nop
@@done:
    jr      ra
    move    v0, t4
.endarea

; ---- centred text: gallery label, credits, date place ----
; x = 160 - (half the pixels - 8); was 8 per character
.org 0x800646E4
    jal     text_px                 ; strlen
.org 0x800646F8
.area 0x80064728 - ., 0
    srl     v1, v0, 1
    addiu   v1, v1, -8
    srl     v0, v0, 4               ; odd or even number of characters
    andi    v0, v0, 1
    sh      v0, 0x78(a0)
    b       0x80064728
    sh      v1, 0x6C(a0)
.endarea
.org 0x80065A0C
    jal     text_px                 ; strlen
.org 0x80065A20
.area 0x80065A58 - ., 0
    srl     v0, v0, 1
    addiu   v0, v0, -8
    b       0x80065A58
    sh      v0, 0x6A(a0)
.endarea
.org 0x8004A5B8                     ; loop that counted two-byte characters into a0
.area 0x8004A5D8 - ., 0
    jal     text_px
    move    a0, a2
    b       0x8004A5D8
    srl     a0, v0, 1
.endarea
.org 0x8004A5F8                     ; a0 is pixels already: three sll v0, v0, 3
    nop
.org 0x8004A610
    nop
.org 0x8004A61C
    nop

; the clear-save screen's two prompts, centred on the screen like the original's: x = 8 + (320 - pixels) / 2
.macro clear_prompts, first, second
.org first
    li      a0, 112                 ; "Press any button."
.org second
    li      a0, 54                  ; "Press SELECT to exit without saving"
.endmacro
    clear_prompts 0x80065F18, 0x80065F30
    clear_prompts 0x80066294, 0x800662AC
    clear_prompts 0x80066348, 0x80066360
    clear_prompts 0x800663E0, 0x800663F8
    clear_prompts 0x800664C0, 0x800664E4
    clear_prompts 0x8006690C, 0x80066924
    clear_prompts 0x80066ABC, 0x80066AD4

; the phone list and the pose viewer draw a heroine's short name at a fixed x, right for its three 16 px cells only
.org 0x80059A38
    jal     phone_name              ; 0x8003AA94
.org 0x800649C8
    jal     pose_name               ; 0x8003AC90

; the PDA map's area names: fixed plates around x = 160, so each text starts at 160 - half its width (a0 is 8 px more)
.org 0x80068ADC
    li      a0, 0x7F                ; 0x70, "Efficus Ginza"
.org 0x80068AF0
    li      a0, 0x83                ; 0x90, "Residential"
.org 0x80068B0C
    li      a0, 0x8E                ; 0x98, "Suburbs"

; the day of a date: "the 2nd", not "day 2" (day_ordinal, in names.asm, ends in sprintf)
.org 0x800579C8
    jal     day_ordinal             ; 0x8006FB20
.org 0x80057D74
    jal     day_ordinal             ; 0x8006FB20

; ---- signed 24-bit string offsets: a script's overflow strings live below 0x801E8000 (tools/insert.py) ----
.org 0x800457A0                     ; 0x42 speaker
    sll     a0, a1, 8
    sra     a0, a0, 8
.org 0x800457AC
    nop
.org 0x80045860                     ; 0x43 line
    jal     op43_string
    lw      v0, 0(v1)
    nop
    nop
    jal     0x80039098
    nop
.org 0x800458F8                     ; string done
    jal     op43_done
    sb      zero, 0xB(v1)
.org 0x80045A00                     ; 0x47 choice: same code, mask replaced
.area 0x80045A40 - ., 0
    lui     v1, hi(CHOICE_N)
    lhu     v1, lo(CHOICE_N)(v1)
    lui     a2, hi(SCRIPT)
    lw      a2, lo(SCRIPT)(a2)
    addiu   v0, v1, 1
    lw      a1, 4(a2)
    sll     v1, v1, 2
    lw      a0, 0(a1)
    addiu   a1, a1, 4
    lui     at, hi(CHOICE_N)
    sh      v0, lo(CHOICE_N)(at)
    lw      v0, 0(a2)
    sll     a0, a0, 8
    sra     a0, a0, 8
    addu    a0, a0, v0
.endarea

.include "asm/names.asm"
.close
