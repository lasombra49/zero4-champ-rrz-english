; Variable-width font for the text VM's 1-byte glyphs (docs/re/text.md). The glyph drawer ($D0:76FA) already
; ORs a glyph in at any pixel x (eight shift variants), so only the pen changes:
;  - $D0:7014 (LDX $069A / STX $00: draw x = pen): draw x = pen - vwf_left[code]  (A = code - 6 here)
;  - $D0:7031 (LDA $069A / ADC #8 / STA $069A): pen += vwf_adv[code]            (code = [$06],y-1 here)
; Kana / kanji / full-width space keep left 0, advance 8 (kanji keep their own +12 at $D0:7060).
; Tables: build/vwf_tables.asm from tools/vwf.py. Code + tables at $FF:F000 (build.py keeps text below).
hirom

org $D07014
    jsl vwf_pre
    nop                 ; 5 bytes replaced

org $D07031
    jsl vwf_adv_pen
    nop #5              ; 9 bytes replaced

org $FFF000
vwf_pre:                ; A = code - 6 (16-bit A/X); out: $00 = draw x; A kept
    pha
    tax
    lda.l vwf_left+6,x
    and #$00FF
    eor #$FFFF
    inc
    clc
    adc $069A
    sta $00
    pla
    rtl

vwf_adv_pen:            ; Y = offset after the glyph byte in [$06]
    phx
    dey
    lda [$06],y
    iny
    and #$00FF
    tax
    lda.l vwf_adv,x
    and #$00FF
    clc
    adc $069A
    sta $069A
    plx
    rtl

incsrc "../build/vwf_tables.asm"
