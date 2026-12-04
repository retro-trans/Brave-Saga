"""Variable-width font (VWF) for Brave Saga's dialogue window.

How the game draws a message (renderer 0x8003D260, window struct 0x80197D14):
  every glyph is one 12x12 SPRT from a 4-line x 24-column sprite grid at
  0x80197D34 (0x14 bytes each, x = 16 + 12*col, y = 160 + 16*line). For each
  glyph the 1bpp font is rasterised into a 16x12 4bpp cell buffer (0x80197C90,
  8 bytes per row) and uploaded with LoadImage to that sprite's own 16 px wide
  texture cell (u = 16*cell).

The VWF hook (at 0x8003D3B8, the 'single byte or prefix?' test) packs as many
English glyphs as fit into one 16 px cell, then moves the cell's sprite to a
pixel cursor (line start x + cursor) and widens it to 16. 24 cells per line
therefore hold 48+ characters, far more than the 288 px the window shows;
line breaks come from the script (F9), wrapped offline by the build.

Encoding (script bytes):
  0x20..0x7E   English (ASCII) -> font in tools/fonts/bs_latin.txt
  everything else unchanged (0x00..0x1F and 0x7F..0xEF original 1-byte glyphs,
  FB..FF xx original 2-byte glyphs, F0..FA control codes).

Resident code/data are copied to kernel RAM 0x8000E800.. by a boot stub that
runs at the EXE entry (0x80011C18) before the game clears its BSS; the stub
and the payload live in the BSS area of the EXE file (0x80190000), which is
all zero in the original and wiped by the game right after the copy.
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from masm import assemble   # noqa: E402
import battleskip          # noqa: E402
import fontstyle           # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_TXT = os.path.join(ROOT, 'tools', 'fonts', 'bs_latin.txt')

EXE_BASE = 0x80010000
ENTRY = 0x80011C18              # lui a0,0x8005 ; addiu a0,a0,-0x3c60 (BSS clear start)
ENTRY_RET = 0x80011C20
FLUSHCACHE = 0x8001568C         # BIOS A(44h) stub in the EXE
STUB = 0x80190000               # in the EXE's BSS (zero in the file, cleared at boot)
PAYLOAD_SRC = 0x80190100

KBASE = 0x8000E800              # resident code (kernel RAM, observed free)
CURSOR = 0x8000EBF0             # dialogue pixel cursor (word)
WIDTHS = 0x8000EC00             # 96 advance bytes for 0x20..0x7F
FONT = 0x8000C000               # 96 glyphs x 12 rows x u16 (bit15 = left), 2304 bytes; own block
FONT_SIZE = 96 * 24
FONT_JSON = os.path.join(ROOT, 'tools', 'fonts', 'fusion-pixel-12px.json')  # Fusion Pixel 12px Proportional Latin (OFL)
KEND = battleskip.PROMPT_LIMIT   # resident block end

DLG_HOOK = 0x8003D3B8           # bltz t2,0x8003d3d8 (delay slot 0x8003D3BC addiu t2,zero,0x100)
DLG_RET = 0x8003D3E8            # after 'jal rasterise' in the renderer
RASTER = 0x8003D908             # (glyph a0, buf a1, colour a2)
CELLBUF = 0x80197C90
SPRITES = 0x80197D34

ROW_SHIFT = 1                   # caps rows 0-8 of the font file -> cell rows 1-9


def load_font(path=None):
    """Return {char: (rows[12] as 16-bit ints, bit15 = left pixel, width, advance)}.
    Default: Fusion Pixel 12px Proportional Latin (tools/fonts/fusion-pixel-12px.json,
    baseline row 10, see docs/fusion-pixel-font-license.md). A .txt path loads the old
    hand-drawn font."""
    path = path or FONT_JSON
    if path.endswith('.txt'):
        return {c: ([b << 8 for b in r], w, a) for c, (r, w, a) in load_font_txt(path).items()}
    import json as _json
    out = {}
    for ch, (adv, rows) in _json.load(open(path))['glyphs'].items():
        cell = [0] * 12
        width = 0
        for y, r in enumerate(rows[:12]):
            bits = 0
            for x, c in enumerate(r):
                if c == '1':
                    bits |= 0x8000 >> x
                    width = max(width, x + 1)
            cell[y] = bits
        out[ch] = (cell, width, adv)
    return out


def load_font_txt(path=FONT_TXT):
    """Return {char: (rows[12] bytes, width, advance)}."""
    txt = open(path, encoding='utf-8').read()
    glyphs = {}
    names = {'space': ' '}
    blocks = re.split(r'^@ ', txt, flags=re.M)[1:]
    for b in blocks:
        lines = b.split('\n')
        head = lines[0].split()
        name, off = head[0], int(head[1])
        adv = None
        for h in head[2:]:
            if h.startswith('adv='):
                adv = int(h[4:])
        ch = names.get(name, name)
        rows = []
        for ln in lines[1:]:
            ln = ln.rstrip()
            if not ln or ln.startswith('#') and set(ln) - set('#.'):
                break
            if set(ln) <= set('#.'):
                rows.append(ln)
            else:
                break
        width = max((len(r.rstrip('.')) for r in rows), default=0)
        cell = [0] * 12
        for i, r in enumerate(rows):
            y = off + i + ROW_SHIFT
            bits = 0
            for x, c in enumerate(r):
                if c == '#':
                    bits |= 0x80 >> x
            if 0 <= y < 12:
                cell[y] = bits
        if adv is None:
            adv = width + 1
        glyphs[ch] = (bytes(cell), width, adv)
    return glyphs


def font_tables(glyphs):
    widths = bytearray(96)
    font = bytearray(FONT_SIZE)
    for c in range(0x20, 0x7F):
        g = glyphs.get(chr(c))
        if g is None:
            continue
        rows, w, adv = g
        if w and w + 1 > adv:
            raise ValueError(f'Glyph {chr(c)!r} has no room for its one-pixel shadow')
        widths[c - 0x20] = adv
        struct.pack_into('<12H', font, (c - 0x20) * 24, *rows)
    return bytes(widths), bytes(font)


def text_width(s, glyphs=None):
    """Pixel width of an English string as the dialogue hook lays it out."""
    glyphs = glyphs or load_font()
    w = 0
    for ch in s:
        g = glyphs.get(ch)
        w += g[2] if g else 12
    return w


DLG_ASM = r'''
; entry from 0x8003D3B8: a0 = text byte just read, s0 = window, 0x1C(s0) = text ptr after it
vwf_dlg:
    sltiu   t2, a0, 0x20
    bnez    t2, orig
    sltiu   t2, a0, 0x7F
    beqz    t2, orig
    nop
    ; ---- English: pack glyphs into the 16 px cell buffer ----
    la      t4, CELLBUF
    li      t5, 24
    move    t6, t4
clr:
    sw      zero, 0(t6)
    addiu   t5, t5, -1
    bnez    t5, clr
    addiu   t6, t6, 4
    move    t7, zero                ; px
glyph:
    la      a3, CELLBUF
    addiu   a2, zero, 8
    jal     STYLED_GLYPH
    move    a1, t7
    move    t7, a1
    ; px += advance(a0)
    la      t5, WIDTHS
    addu    t5, t5, a0
    lbu     t6, -0x20(t5)
    nop
    addu    t7, t7, t6
    ; peek the next byte: pack it too if it is English and still fits
    lw      t0, 0x1C(s0)
    nop
    lbu     a0, 0(t0)
    nop
    sltiu   t2, a0, 0x20
    bnez    t2, place
    sltiu   t2, a0, 0x7F
    beqz    t2, place
    la      t5, WIDTHS
    addu    t5, t5, a0
    lbu     t6, -0x20(t5)
    nop
    addu    t6, t6, t7
    sltiu   t2, t6, 17
    beqz    t2, place
    addiu   t0, t0, 1
    b       glyph
    sw      t0, 0x1C(s0)
orig:
    ; original single / two byte glyph (same as 0x8003D3B4..0x8003D3E4)
    addiu   t2, a0, -0xFB
    bltz    t2, orig1
    li      t2, 0x100
    subu    t2, t2, a0
    sll     t2, t2, 8
    lw      t0, 0x1C(s0)
    nop
    lbu     a0, 0(t0)
    addiu   t0, t0, 1
    or      a0, a0, t2
    sw      t0, 0x1C(s0)
orig1:
    la      a1, CELLBUF
    jal     RASTER
    li      a2, 1
    li      t7, 12
place:
    ; cursor: reset at column 0 of a line
    lbu     t1, 9(s0)               ; col
    la      t3, CURSOR
    lw      t2, 0(t3)
    bnez    t1, havecur
    nop
    move    t2, zero
havecur:
    lbu     t0, 8(s0)               ; line
    sll     t4, t0, 3
    sll     t5, t0, 4
    addu    t4, t4, t5              ; line*24
    sll     t5, t4, 2
    sll     t4, t4, 4
    addu    t4, t4, t5              ; *0x14
    la      t5, SPRITES
    addu    t4, t4, t5              ; line's first sprite
    sll     t5, t1, 2
    sll     t6, t1, 4
    addu    t5, t5, t6              ; col*0x14
    addu    t5, t5, t4              ; this sprite
    lh      t6, 8(t4)
    nop
    addu    t6, t6, t2
    sh      t6, 8(t5)
    li      t6, 16
    sh      t6, 0x10(t5)
    addu    t2, t2, t7
    sw      t2, 0(t3)
    j       DLG_RET
    nop
'''

# ---------------------------------------------------------------- UI strings
# 0x8003DAA4 draw_str(dst a0, str a1, count a2): the game's fixed-length string drawer
# (unit / weapon names, 21 callers). Original: per SJIS halfword call 0x8003D970(code,
# dst, 0x80) and dst += 6 bytes (12 px, 4bpp, 128-byte rows); count 0 = until NUL.
# Replacement: ASCII bytes are drawn from the Latin font at a pixel cursor (proportional),
# SJIS pairs through the original glyph drawer at the next even pixel; stops at NUL or
# when the cursor would pass count*12 px (count 0 = no limit).
UI_HOOK = 0x8003DAA4
UI_BASE = 0x8000F100
SJIS_DRAW = 0x8003D970

UI_ASM = r'''
ui_str:
    addiu   sp, sp, -0x20
    sw      s0, 0(sp)
    sw      s1, 4(sp)
    sw      s2, 8(sp)
    sw      s3, 12(sp)
    sw      ra, 16(sp)
    move    s0, a0                  ; buffer (row 0, x 0)
    move    s1, a1                  ; string
    sll     s2, a2, 3
    sll     a2, a2, 2
    addu    s2, s2, a2              ; pixel limit = count*12 (0 = none)
    move    s3, zero                ; px cursor
    ; (0.6.0) English string with a field width: clear the field (rows 0..11, count*12 px)
    ; first. The Japanese strings were padded to the field, so the original drawer
    ; overwrote all of it; ASCII is OR-ed in, so without this a shorter name drawn over
    ; a longer one (terrain box) mixes the two. Japanese strings are drawn as before.
    beqz    s2, uloop
    lbu     t0, 0(s1)
    nop
    sltiu   t1, t0, 0x20
    bnez    t1, uloop
    sltiu   t1, t0, 0x80
    beqz    t1, uloop
    srl     t2, s2, 1               ; bytes per row
    li      t9, 12
    move    t6, s0
uclrrow:
    move    t3, t6
    move    t4, t2
uclr:
    sb      zero, 0(t3)
    addiu   t4, t4, -1
    bnez    t4, uclr
    addiu   t3, t3, 1
    addiu   t9, t9, -1
    bnez    t9, uclrrow
    addiu   t6, t6, 0x80
uloop:
    lbu     t0, 0(s1)
    nop
    beqz    t0, udone
    sltiu   t1, t0, 0x80
    beqz    t1, usjis
    nop
    ; ---- ASCII
    sltiu   t1, t0, 0x20
    bnez    t1, uskip1
    la      t5, WIDTHS
    addu    t5, t5, t0
    lbu     t7, -0x20(t5)           ; advance
    nop
    beqz    s2, uasc
    addu    t1, s3, t7
    sltu    t1, s2, t1
    bnez    t1, udone
    nop
uasc:
    move    a0, t0
    move    a1, s3
    addiu   a2, zero, 0x80
    move    a3, s0
    jal     STYLED_GLYPH
    addu    s3, s3, t7
uskip1:
    b       uloop
    addiu   s1, s1, 1
usjis:
    ; ---- SJIS pair: code as lhu would read it (second byte high)
    lbu     t1, 1(s1)
    addiu   s3, s3, 1
    srl     s3, s3, 1
    sll     s3, s3, 1               ; even pixel
    beqz    s2, usj1
    addiu   t2, s3, 12
    sltu    t2, s2, t2
    bnez    t2, udone
    nop
usj1:
    sll     t1, t1, 8
    or      a0, t0, t1
    srl     t2, s3, 1
    addu    a1, s0, t2
    jal     SJIS_DRAW
    li      a2, 0x80
    addiu   s3, s3, 12
    b       uloop
    addiu   s1, s1, 2
udone:
    lw      s0, 0(sp)
    lw      s1, 4(sp)
    lw      s2, 8(sp)
    lw      s3, 12(sp)
    lw      ra, 16(sp)
    jr      ra
    addiu   sp, sp, 0x20
'''

# ---------------------------------------------------------------- lab printer
# 0x801C3E70 printer(fmt, x, y, count, ...) draws LABO.BIN/LABOTXT.TXT lines (lab and
# tutorial screens). It reads the text as 2-byte units (lhu), looks each code up in
# FONTTBL and LoadImages a 16x16 4bpp glyph cell at canvas (*0x801C7698 + x/4,
# *0x801C769A + y), 12 px advance. Every unit stays 2 bytes (the loader, the typewriter
# index 0x801C71BF and the %s cursor all count halfwords), so English is stored as
# PAIRS of ASCII bytes: a unit whose first byte is 0x20..0x7F is an English pair
# (second byte 0x7F = zero-width pad for odd runs, 0x00 = end). The hook replaces the
# "is it the * break?" test at 0x801C4A70 (reached for every code except the yen line
# break): English pairs are drawn here with the Latin font at a pixel pen and the
# printer continues at its loop step 0x801C4F1C; other codes go back to 0x801C4A78.
#
# Drawing: the canvas is 4bpp, so an upload can only start on a 4 px boundary. Each
# pair is composed in LAB_BUF from x0 = x & ~3; the pixels left of x in that first
# column come from LAB_CARRY (the last column of the previous English upload, valid
# when the pen is exactly where that upload ended: LAB_KEY = x | y << 16). The upload
# is just wide enough for the pair (whole 4 px columns, 16 rows like the original cells).
# DrawSync(0) runs before the buffer is reused (LoadImage is queued, not copied).
# A Japanese glyph right after English text starts on the next 4 px boundary.
LAB_HOOK = 0x801C4A70           # lhu v0,0x36(fp) ; lui v1,0x801a  (the * test)
LAB_HOOK_ORIG = (0x97C20036, 0x3C03801A)
LAB_RET_JP = 0x801C4A78         # lhu v1,-0xe14(v1) ; bne v0,v1 ...
LAB_NEXT = 0x801C4F1C           # loop step (units drawn++)
LAB_STATE = 0x801C71BA          # 0 text, 1 inside a %s argument, 2 inside %d
LAB_FLAGS = 0x801C71BB          # bit 0x10/0x20: last glyph was an 8 px digit (catch-up +4)
LAB_PEN = 0x801C71C0            # typewriter pen x (h), y (h) at +2
LAB_CANVAS = 0x801C7698         # canvas VRAM x (halfwords, h), y (h) at +2
LOADIMG4 = 0x80019D1C           # (src, mode 0 = 4bpp, 0, vx, vy, w px, h)
DRAWSYNC = 0x8001A338
LAB_BASE = 0x8000F400
LAB_KEY = 0x8000F900            # word
LAB_CARRY = 0x8000F910          # 16 halfwords
LAB_BUF = 0x8000F940            # 256 bytes (pair: <= 3 + 2*7 px -> 20 px -> 10 bytes x 16 rows)
LAB_END = 0x8000FA40

LAB_ASM = r'''
lab_vwf:
    lhu     v0, 0x36(fp)
    nop
    andi    t0, v0, 0xFF
    sltiu   t1, t0, 0x20
    bnez    t1, lab_jp
    sltiu   t1, t0, 0x80
    beqz    t1, lab_jp
    nop
    ; ---- English pair
    addiu   sp, sp, -0x40
    sw      s0, 0x1C(sp)
    sw      s1, 0x20(sp)
    sw      s2, 0x24(sp)
    sw      s3, 0x28(sp)
    sw      s4, 0x2C(sp)
    sw      s5, 0x30(sp)
    sw      s6, 0x34(sp)
    sw      s7, 0x38(sp)
    sw      ra, 0x3C(sp)
    move    s0, v0                  ; c1 | c2 << 8
    lh      s5, 0x30(fp)            ; count (> 0: typewriter, pen in LAB_PEN)
    ; digit catch-up, as the original does for a 12 px glyph after 8 px digits
    la      t3, LAB_FLAGS
    lbu     t0, 0(t3)
    nop
    andi    t1, t0, 0x30
    beqz    t1, lpos
    andi    t1, t0, 0x10
    lhu     t2, 0x2C(fp)
    nop
    addiu   t2, t2, 4
    sh      t2, 0x2C(fp)
    beqz    t1, lcu1
    nop
    andi    t0, t0, 0xEF
    sb      t0, 0(t3)
lcu1:
    blez    s5, lpos
    nop
    la      t4, LAB_PEN
    lhu     t2, 0(t4)
    nop
    addiu   t2, t2, 4
    sh      t2, 0(t4)
    andi    t0, t0, 0xDF
    sb      t0, 0(t3)
lpos:
    la      t4, LAB_PEN
    lh      s1, 0x2C(fp)            ; x
    lh      s2, 0x2E(fp)            ; y
    blez    s5, lpos1
    nop
    lh      s1, 0(t4)
    lh      s2, 2(t4)
lpos1:
    andi    a0, s0, 0xFF
    jal     ladv
    nop
    move    s3, v0                  ; advance of c1
    srl     a0, s0, 8
    jal     ladv
    nop
    addu    s4, s3, v0              ; advance of the pair
    jal     DRAWSYNC                ; LAB_BUF may still be queued for the last upload
    move    a0, zero
    andi    s6, s1, 3               ; sub-column offset
    addu    t0, s6, s4
    addiu   t0, t0, 3
    srl     t0, t0, 2               ; columns of 4 px
    beqz    t0, ladvance
    sll     s7, t0, 1               ; stride (bytes per row)
    ; clear the buffer
    la      t1, LAB_BUF
    li      t2, 64
lclr:
    sw      zero, 0(t1)
    addiu   t2, t2, -1
    bnez    t2, lclr
    addiu   t1, t1, 4
    ; carry the pixels left of x from the previous English upload
    beqz    s6, ldraw
    andi    t0, s1, 0xFFFF
    sll     t1, s2, 16
    or      t0, t0, t1
    la      t1, LAB_KEY
    lw      t1, 0(t1)
    nop
    bne     t0, t1, ldraw
    sll     t2, s6, 2
    li      t3, 1
    sllv    t3, t3, t2
    addiu   t3, t3, -1              ; mask of the pixels left of x
    la      t4, LAB_CARRY
    la      t5, LAB_BUF
    li      t9, 16
lcin:
    lhu     t6, 0(t4)
    addiu   t4, t4, 2
    and     t6, t6, t3
    sh      t6, 0(t5)
    addiu   t9, t9, -1
    bnez    t9, lcin
    addu    t5, t5, s7
ldraw:
    andi    a0, s0, 0xFF
    move    a1, s6
    jal     lglyph
    move    a2, s7
    srl     a0, s0, 8
    addu    a1, s6, s3
    jal     lglyph
    move    a2, s7
    ; upload: LOADIMG4(buf, 0, 0, canvas_x + x/4, canvas_y + y, w, 16)
    la      t0, LAB_CANVAS
    lh      t1, 0(t0)
    lh      t2, 2(t0)
    sra     t3, s1, 2
    addu    a3, t1, t3
    addu    t2, t2, s2
    sw      t2, 0x10(sp)
    sll     t4, s7, 1               ; width in px
    sw      t4, 0x14(sp)
    li      t4, 16
    sw      t4, 0x18(sp)
    la      a0, LAB_BUF
    move    a1, zero
    jal     LOADIMG4
    move    a2, zero
    ; remember where this upload ended and its last column
    addu    t0, s1, s4
    andi    t0, t0, 0xFFFF
    sll     t1, s2, 16
    or      t0, t0, t1
    la      t1, LAB_KEY
    sw      t0, 0(t1)
    addu    t0, s6, s4
    srl     t0, t0, 2
    sll     t0, t0, 1
    la      t5, LAB_BUF
    addu    t5, t5, t0
    la      t4, LAB_CARRY
    li      t9, 16
lcout:
    lhu     t6, 0(t5)
    addu    t5, t5, s7
    sh      t6, 0(t4)
    addiu   t9, t9, -1
    bnez    t9, lcout
    addiu   t4, t4, 2
ladvance:
    lhu     t0, 0x2C(fp)
    nop
    addu    t0, t0, s4
    sh      t0, 0x2C(fp)
    blez    s5, lfin
    nop
    la      t1, LAB_PEN
    lhu     t0, 0(t1)
    nop
    addu    t0, t0, s4
    sh      t0, 0(t1)
lfin:
    ; "x" NUL as the last pair of a %s argument (odd-length ASCII name filling its field):
    ; end the argument here, as the printer does when the next unit is NUL (0x801C4774)
    srl     t0, s0, 8
    bnez    t0, lfin2
    nop
    la      t1, LAB_STATE
    lbu     t2, 0(t1)
    li      t3, 1
    bne     t2, t3, lfin2
    nop
    sb      zero, 0(t1)
    blez    s5, lend0
    nop
    lbu     t2, 5(t1)               ; typewriter unit index 0x801C71BF
    nop
    addiu   t2, t2, 1
    b       lfin2
    sb      t2, 5(t1)
lend0:
    bnez    s5, lfin2
    nop
    lw      t2, 0x24(fp)            ; skip the 's' of %s
    nop
    addiu   t2, t2, 1
    sw      t2, 0x24(fp)
lfin2:
    lw      s0, 0x1C(sp)
    lw      s1, 0x20(sp)
    lw      s2, 0x24(sp)
    lw      s3, 0x28(sp)
    lw      s4, 0x2C(sp)
    lw      s5, 0x30(sp)
    lw      s6, 0x34(sp)
    lw      s7, 0x38(sp)
    lw      ra, 0x3C(sp)
    addiu   sp, sp, 0x40
    j       LAB_NEXT
    nop

; ---- Japanese / other code: after English, start on the next 4 px boundary
lab_jp:
    la      t5, LAB_KEY
    lw      t4, 0(t5)
    lh      t0, 0x30(fp)
    lh      t1, 0x2C(fp)
    lh      t2, 0x2E(fp)
    blez    t0, ljp1
    nop
    la      t3, LAB_PEN
    lh      t1, 0(t3)
    lh      t2, 2(t3)
ljp1:
    andi    t6, t1, 0xFFFF
    sll     t7, t2, 16
    or      t6, t6, t7
    bne     t6, t4, ljpret
    andi    t6, t1, 3
    beqz    t6, ljpret
    sw      zero, 0(t5)
    li      t7, 4
    subu    t7, t7, t6
    lhu     t6, 0x2C(fp)
    nop
    addu    t6, t6, t7
    sh      t6, 0x2C(fp)
    blez    t0, ljpret
    nop
    la      t3, LAB_PEN
    lhu     t6, 0(t3)
    nop
    addu    t6, t6, t7
    sh      t6, 0(t3)
ljpret:
    lhu     v0, 0x36(fp)
    lui     v1, 0x801A
    j       LAB_RET_JP
    nop

; v0 = advance of byte a0 (0 outside 0x20..0x7F; 0x7F = zero-width pad)
ladv:
    sltiu   t0, a0, 0x20
    bnez    t0, ladv0
    sltiu   t0, a0, 0x80
    beqz    t0, ladv0
    nop
    la      t1, WIDTHS
    addu    t1, t1, a0
    lbu     v0, -0x20(t1)
    jr      ra
    nop
ladv0:
    jr      ra
    move    v0, zero

; Draw glyph a0 (0x21..0x7E) into LAB_BUF at pixel a1, row stride a2.
lglyph:
    sltiu   t0, a0, 0x21
    bnez    t0, lgret
    sltiu   t0, a0, 0x7F
    beqz    t0, lgret
    lui     a3, %hi(LAB_BUF)
    j       STYLED_GLYPH
    addiu   a3, a3, %lo(LAB_BUF)
lgret:
    jr      ra
    nop
'''

STUB_ASM = r'''
stub:
    la      t0, PAYLOAD_SRC
    la      t1, KBASE
    la      t2, PAYLOAD_END
copy:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    sw      t3, 0(t1)
    bne     t0, t2, copy
    addiu   t1, t1, 4
    la      t1, FONT
    la      t2, FONT_END
copy2:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    sw      t3, 0(t1)
    bne     t1, t2, copy2
    addiu   t1, t1, 4
    jal     FLUSHCACHE
    nop
    lui     a0, 0x8005
    j       ENTRY_RET
    addiu   a0, a0, -0x3C60
'''


def build_payload(glyphs=None):
    glyphs = glyphs or load_font()
    widths, font = font_tables(glyphs)
    style, style_labels = fontstyle.payload(FONT)
    glyph_drawer = style_labels['styled_glyph']
    sym = dict(CELLBUF=CELLBUF, FONT=FONT, WIDTHS=WIDTHS, CURSOR=CURSOR, SPRITES=SPRITES,
               RASTER=RASTER, DLG_RET=DLG_RET, STYLED_GLYPH=glyph_drawer)
    code, labels = assemble(DLG_ASM, base=KBASE, symbols=sym)
    assert KBASE + len(code) <= CURSOR, hex(KBASE + len(code))
    img = bytearray(KEND - KBASE)
    img[0:len(code)] = code
    assert WIDTHS + len(widths) <= fontstyle.BASE and fontstyle.LIMIT <= battleskip.BASE
    img[fontstyle.BASE - KBASE:fontstyle.BASE - KBASE + len(style)] = style
    labels.update(style_labels)
    ucode, ulabels = assemble(UI_ASM, base=UI_BASE, symbols=dict(
        WIDTHS=WIDTHS, STYLED_GLYPH=glyph_drawer, SJIS_DRAW=SJIS_DRAW))
    assert UI_BASE + len(ucode) <= LAB_BASE, hex(UI_BASE + len(ucode))
    img[UI_BASE - KBASE:UI_BASE - KBASE + len(ucode)] = ucode
    labels.update(ulabels)
    bcode, blabels = battleskip.payload()
    assert battleskip.LIMIT <= UI_BASE
    img[battleskip.BASE - KBASE:battleskip.BASE - KBASE + len(bcode)] = bcode
    labels.update(blabels)
    lsym = dict(WIDTHS=WIDTHS, FONT=FONT, LAB_KEY=LAB_KEY, LAB_CARRY=LAB_CARRY, LAB_BUF=LAB_BUF,
                LAB_FLAGS=LAB_FLAGS, LAB_STATE=LAB_STATE, LAB_PEN=LAB_PEN, LAB_CANVAS=LAB_CANVAS, LOADIMG4=LOADIMG4,
                DRAWSYNC=DRAWSYNC, LAB_NEXT=LAB_NEXT, LAB_RET_JP=LAB_RET_JP, STYLED_GLYPH=glyph_drawer)
    lcode, llabels = assemble(LAB_ASM, base=LAB_BASE, symbols=lsym)
    assert LAB_BASE + len(lcode) <= LAB_KEY, hex(LAB_BASE + len(lcode))
    assert LAB_END <= KEND
    # a composed pair spans <= 3 + 2*max_adv px -> ceil/4 columns * 2 bytes * 16 rows in LAB_BUF (256 bytes)
    assert (3 + 2 * max(widths) + 3) // 4 * 2 * 16 <= 256, max(widths)
    img[LAB_BASE - KBASE:LAB_BASE - KBASE + len(lcode)] = lcode
    labels.update(llabels)
    prompt = battleskip.prompt_payload(glyphs)
    assert LAB_END <= battleskip.PROMPT_BASE
    start = battleskip.PROMPT_BASE - KBASE
    img[start:start + len(prompt)] = prompt
    img[WIDTHS - KBASE:WIDTHS - KBASE + 96] = widths
    assert len(font) == FONT_SIZE
    return bytes(img), labels


def j(target):
    return 0x08000000 | ((target >> 2) & 0x3FFFFFF)


def font_image(glyphs=None):
    return font_tables(glyphs or load_font())[1]


def patch_exe(exe, glyphs=None):
    """Return patched EXE bytes and a list of (addr, len, what) patch records."""
    exe = bytearray(exe)
    rec = []

    def put(addr, data, what):
        o = addr - EXE_BASE + 0x800
        exe[o:o + len(data)] = data
        rec.append((addr, len(data), what))

    payload, labels = build_payload(glyphs)
    pend = PAYLOAD_SRC + len(payload)
    font = font_image(glyphs)
    stub, _ = assemble(STUB_ASM, base=STUB, symbols=dict(
        PAYLOAD_SRC=PAYLOAD_SRC, PAYLOAD_END=pend, KBASE=KBASE, FLUSHCACHE=FLUSHCACHE,
        ENTRY_RET=ENTRY_RET, FONT=FONT, FONT_END=FONT + FONT_SIZE - 4))
    payload = payload + font
    pend = PAYLOAD_SRC + len(payload)
    assert STUB + len(stub) <= PAYLOAD_SRC
    o = STUB - EXE_BASE + 0x800
    assert not any(exe[o:o + (pend - STUB)]), 'stub/payload area not empty'
    put(STUB, stub, 'boot stub')
    put(PAYLOAD_SRC, payload, 'resident payload -> 0x%08X' % KBASE)
    put(ENTRY, struct.pack('<II', j(STUB), 0), 'entry -> boot stub')
    put(DLG_HOOK, struct.pack('<I', j(labels['vwf_dlg'])), 'dialogue VWF hook')
    put(UI_HOOK, struct.pack('<II', j(labels['ui_str']), 0), 'UI string drawer -> ui_str')
    o = LAB_HOOK - EXE_BASE + 0x800
    assert struct.unpack_from('<II', exe, o) == LAB_HOOK_ORIG, 'lab printer hook site changed'
    put(LAB_HOOK, struct.pack('<II', j(labels['lab_vwf']), 0), 'lab printer VWF hook (ASCII pairs)')
    exe, battle_records = battleskip.patch_exe(exe, labels)
    exe, style_records = fontstyle.patch_exe(exe, labels)
    return exe, rec + battle_records + style_records


if __name__ == '__main__':
    g = load_font()
    payload, labels = build_payload(g)
    print('code end 0x%08X, font %d glyphs' % (KBASE + labels.get('__end__', 0), len(g)))
    for k in sorted(labels, key=labels.get):
        print('  %-10s %08X' % (k, labels[k]))
