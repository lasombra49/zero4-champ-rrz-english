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

; Text colour attributes ($D0:7073/7083, when $06BC != 0): the attribute map $7E:2800 gets columns pen/8 .. +1
; (X=0), .. +2 (X=2) or just pen/8 (X=4). With the VWF the pen can reach x 240+, so the last column hit the box
; frame (column 31): a white bar on the frame that stayed (visual QA 2026-11-11). Clamp the start column so the
; last coloured column is at most 30.
org $D0709E
    jsl vwf_attrcol     ; LDA $069A / LSR / LSR / LSR (6 bytes) replaced
    nop #2

org $FFF000
vwf_attrcol:            ; 16-bit A; X = 0 / 2 / 4 (2 / 3 / 1 columns); out: A = start column
    lda $069A
    lsr
    lsr
    lsr
    cpx #$0002
    beq .three
    cpx #$0004
    beq .one
    cmp.w #29           ; two columns: start <= 29
    bcc .ok
    lda.w #29
    rtl
.three:
    cmp.w #28           ; three columns: start <= 28
    bcc .ok
    lda.w #28
    rtl
.one:
    cmp.w #30           ; one column: start <= 30
    bcc .ok
    lda.w #30
.ok:
    rtl

vwf_pre:               ; A = code - 6 (16-bit A/X); out: $00 = draw x; A kept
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
