"""Shared 4bpp glyph drawing and palette extensions for the translated Latin font."""
import struct

from masm import assemble


BASE = 0x8000EC60
LIMIT = 0x8000EE00
DIALOGUE_PALETTE_CALL = 0x8003D674
LAB_PALETTE_CALL = 0x801C38F8

# The first eight indices are left to the game's existing text and interface colors.
SHADES = (30, 29, 28, 27, 26, 25, 24)
SHADOW = 15
FONT_ROWS = (1, 1, 8, 8, 9, 10, 11, 12, 13, 14, 14, 14)
RETAIL_TEXT_COLORS = (0x7FFF, 0x4210, 0x7FE0, 0x7C00, 0x03FF)


def palette_words():
    colors = []
    for original in RETAIL_TEXT_COLORS:
        components = [(original >> bit) & 31 for bit in (0, 5, 10)]
        for shade in SHADES:
            colors.append(sum(((component * shade + 15) // 31) << bit
                              for component, bit in zip(components, (0, 5, 10))))
        colors.append(5 * 0x421)
    return colors


def payload(font):
    rows = ', '.join(str(color) for color in FONT_ROWS)
    colors = ', '.join(str(color) for color in palette_words())
    code, labels = assemble(f'''
; a0 = ASCII, a1 = pixel x, a2 = row stride in bytes, a3 = buffer. Keep a0 and a1.
styled_glyph:
    addiu   sp, sp, -8
    sw      a0, 0(sp)
    addiu   t0, a0, -0x20
    sll     t1, t0, 4
    sll     t0, t0, 3
    addu    t0, t0, t1
    la      t1, FONT
    addu    t0, t0, t1
    la      t1, ink_by_row
    addiu   t2, zero, 12
    move    t3, zero
styled_row:
    lhu     t4, 0(t0)
    lbu     t5, 0(t1)
    srl     t6, t3, 1
    move    t3, t4
    or      t7, t4, t6
    move    t8, a1
styled_pixel:
    beqz    t7, styled_row_end
    andi    t9, t7, 0x8000
    beqz    t9, styled_next
    andi    t9, t4, 0x8000
    srl     v0, t8, 1
    addu    v0, a3, v0
    lbu     v1, 0(v0)
    andi    t6, t8, 1
    sll     t6, t6, 2
    bnez    t9, styled_write
    move    t9, t5
    srlv    t9, v1, t6
    andi    t9, t9, 15
    bnez    t9, styled_next       # Shadows only occupy currently transparent pixels.
    addiu   t9, zero, {SHADOW}
styled_write:
    addiu   a0, zero, 15
    sllv    a0, a0, t6
    nor     a0, a0, zero
    and     v1, v1, a0
    sllv    t9, t9, t6
    or      v1, v1, t9
    sb      v1, 0(v0)
styled_next:
    sll     t4, t4, 1
    sll     t7, t7, 1
    andi    t7, t7, 0xFFFF
    b       styled_pixel
    addiu   t8, t8, 1
styled_row_end:
    addiu   t0, t0, 2
    addiu   t1, t1, 1
    addiu   t2, t2, -1
    bnez    t2, styled_row
    addu    a3, a3, a2
    lw      a0, 0(sp)
    jr      ra
    addiu   sp, sp, 8

dialogue_palette:
    la      t7, 0x8003F5C4        # Original dialogue CLUT uploader.
    addiu   t2, zero, 5
    b       extend_palette
    addiu   t1, a1, 16
lab_palette:
    la      t7, 0x80019E04        # Original lab CLUT uploader.
    addiu   t2, zero, 1
    addiu   t1, a0, 16
extend_palette:
    la      t0, palette_data
palette_bank:
    lw      t3, 0(t0)
    lw      t4, 4(t0)
    lw      t5, 8(t0)
    lw      t6, 12(t0)
    sw      t3, 0(t1)
    sw      t4, 4(t1)
    sw      t5, 8(t1)
    sw      t6, 12(t1)
    addiu   t0, t0, 16
    addiu   t2, t2, -1
    bnez    t2, palette_bank
    addiu   t1, t1, 32
    jr      t7
    nop
ink_by_row:
    .byte   {rows}
palette_data:
    .half   {colors}
''', base=BASE, symbols={'FONT': font})
    if BASE + len(code) > LIMIT:
        raise ValueError('Styled font routine exceeds its resident code space')
    return code, labels


def hook_words(labels):
    def jal(addr):
        return 0x0C000000 | ((addr >> 2) & 0x3FFFFFF)

    return {
        DIALOGUE_PALETTE_CALL: (jal(0x8003F5C4), jal(labels['dialogue_palette'])),
        LAB_PALETTE_CALL: (jal(0x80019E04), jal(labels['lab_palette'])),
    }


def patch_exe(exe, labels):
    exe = bytearray(exe)
    records = []
    for address, (original, replacement) in hook_words(labels).items():
        offset = address - 0x80010000 + 0x800
        if struct.unpack_from('<I', exe, offset)[0] != original:
            raise ValueError(f'Unexpected text palette code at {address:08X}')
        struct.pack_into('<I', exe, offset, replacement)
        records.append((address, 4, 'shared font palette hook'))
    return bytes(exe), records
