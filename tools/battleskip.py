"""Advance the native battle logic while bypassing hidden rendering work."""
import struct

from masm import assemble


BASE = 0x8000EE00
LIMIT = 0x8000F100
BATCH = 32
PROMPT_BASE = 0x8000FA40
PROMPT_LIMIT = 0x80010000
PROMPT_TEXT = 'Press START to skip'
PROMPT_X = 8
PROMPT_Y = 7

ASM = r'''
battle_enter:
    lui     t0, %hi(skip_ticks)
    sw      zero, %lo(skip_ticks)(t0)
    addiu   t1, zero, 1
    jr      ra
    sb      t1, %lo(battle_active)(t0)
battle_leave:
    lui     t0, %hi(skip_ticks)
    j       NATIVE_CLEANUP
    sw      zero, %lo(skip_ticks)(t0)

; Poll Start during the entrance as well as during the attack loop.
intro_frame:
    addiu   sp, sp, -8
    sw      ra, 4(sp)
    jal     PAD_READ
    nop
    lw      ra, 4(sp)
    addiu   sp, sp, 8
    b       eligible
    lui     t0, %hi(skip_ticks)

frame_end:
    lui     t0, 0x801A
    lbu     t1, -0x2018(t0)       # Battle phase after the original update.
    lui     t0, %hi(skip_ticks)
    sltiu   t2, t1, 6
    bnez    t2, eligible
    addiu   t2, t1, -8
    sltiu   t2, t2, 5
    beqz    t2, present           # Restore ordinary pacing at the results.
    nop
eligible:
    lbu     t3, %lo(skip_ticks)(t0)
    lui     t1, 0x8005
    bnez    t3, advance
    nop
    lhu     t2, 0x65F0(t1)
    addiu   t3, zero, BATCH
    andi    t2, t2, 8
    beqz    t2, SHOW_PROMPT
    nop
    lbu     t1, %lo(battle_xa)(t0)
    sb      t3, %lo(skip_ticks)(t0)
    beqz    t1, advance
    nop
    addiu   sp, sp, -8
    sw      ra, 4(sp)
    jal     END_XA                # Let the game's CD callback stop battle speech.
    nop
    lw      ra, 4(sp)
    lui     t0, %hi(skip_ticks)
    addiu   t3, zero, BATCH
    addiu   sp, sp, 8
advance:
    addiu   t3, t3, -1
    bnez    t3, no_draw
    sb      t3, %lo(skip_ticks)(t0)
    addiu   t3, zero, BATCH
    j       VSYNC
    sb      t3, %lo(skip_ticks)(t0)
present:
    lbu     t3, %lo(skip_ticks)(t0)
    sb      zero, %lo(skip_ticks)(t0)
    beqz    t3, normal_wait
    nop
    sb      t3, %lo(refresh_status)(t0)
normal_wait:
    j       FLIP_AND_WAIT
    move    a0, zero

background_tiles:
    lui     t2, %hi(BUILD_TILES)
    b       draw_if_visible
    addiu   t2, t2, %lo(BUILD_TILES)
unit_frames:
    lui     t2, %hi(BUILD_UNIT_FRAMES)
    b       draw_if_visible
    addiu   t2, t2, %lo(BUILD_UNIT_FRAMES)
copy_entrance_frame:
    lui     t2, %hi(COPY_ENTRANCE)
    b       draw_if_visible
    addiu   t2, t2, %lo(COPY_ENTRANCE)
battle_voice_bank:
    lui     t2, %hi(NATIVE_VOICE_BANK)
    b       draw_if_visible
    addiu   t2, t2, %lo(NATIVE_VOICE_BANK)
battle_voice:
    lui     t2, %hi(NATIVE_VOICE)
    b       draw_if_visible
    addiu   t2, t2, %lo(NATIVE_VOICE)
battle_voice_stop:
    lui     t2, %hi(NATIVE_VOICE_STOP)
    b       draw_if_visible
    addiu   t2, t2, %lo(NATIVE_VOICE_STOP)
battle_xa_start:
    lui     t0, %hi(skip_ticks)
    lbu     t1, %lo(battle_active)(t0)
    lbu     t2, %lo(skip_ticks)(t0)
    beqz    t1, play_xa
    nop
    bnez    t2, no_draw
    nop
    sb      t1, %lo(battle_xa)(t0)
play_xa:
    j       NATIVE_XA
    nop
draw:
    la      t2, DRAW_OTAG
draw_if_visible:
    lui     t0, %hi(skip_ticks)
    lbu     t0, %lo(skip_ticks)(t0)
    nop
    bnez    t0, no_draw
    nop
    jr      t2
    nop
no_draw:
    jr      ra
    nop

; 0x80040264 only prepares the HUD. Skip its per-tick names, numbers and
; uploads, then redraw the final HP and EP at the first visible HUD update.
status_window:
    lui     t0, %hi(skip_ticks)
    lbu     t1, %lo(skip_ticks)(t0)
    move    s1, a1
    bnez    t1, status_hidden
    andi    a2, a2, 1
    lbu     t1, %lo(refresh_status)(t0)
    sb      zero, %lo(refresh_status)(t0)
    or      a2, a2, t1
    beqz    a2, status_sprites
    nop
    j       0x8004028C
    nop
status_sprites:
    j       0x800402B4
    nop
status_hidden:
    j       0x80040388
    nop

; Execute the last entrance fade step using the game's own palette updates.
entrance_fade:
    lui     t0, %hi(skip_ticks)
    lbu     t1, %lo(skip_ticks)(t0)
    lui     t0, 0x801A
    beqz    t1, fade_original
    addiu   t1, zero, 1
    sb      t1, -0x40C1(t0)
fade_original:
    j       NATIVE_FADE
    nop

; Complete the remaining camera increments, then use the original final step.
entrance_scroll:
    lui     t0, %hi(skip_ticks)
    lbu     t1, %lo(skip_ticks)(t0)
    lui     t0, 0x801A
    beqz    t1, scroll_original
    addiu   t0, t0, -0x40D4
    lbu     t1, 0x12(t0)
    addiu   t2, zero, 31
    lw      t3, 0x2C(t0)
    subu    t1, t2, t1
    sll     t1, t1, 7
    subu    t3, t3, t1
    sw      t3, 0x2C(t0)
    sb      t2, 0x12(t0)
scroll_original:
    j       NATIVE_SCROLL
    nop

; HP drains and recovery change one table entry per tick. Run their stock
; updates consecutively, with a cap of 128 ticks before returning to the loop.
phase_update:
    lui     t0, %hi(skip_ticks)
    lbu     t1, %lo(skip_ticks)(t0)
    lui     t0, 0x801A
    beqz    t1, native_phase
    addiu   t0, t0, -0x2018
    lbu     t1, 0(t0)
    addiu   t2, zero, 0x1024      # Phases 2, 5, 12.
    srlv    t2, t2, t1
    andi    t2, t2, 1
    beqz    t2, native_phase
    nop
    addiu   sp, sp, -16
    sw      ra, 12(sp)
    sw      t1, 8(sp)
    addiu   t1, zero, 128
    sw      t1, 4(sp)
drain:
    jal     NATIVE_PHASE
    nop
    lui     t0, 0x801A
    lbu     t0, -0x2018(t0)
    lw      t1, 8(sp)
    lw      t2, 4(sp)
    bne     t0, t1, drain_done
    nop
    addiu   t2, t2, -1
    bnez    t2, drain
    sw      t2, 4(sp)
drain_done:
    lw      ra, 12(sp)
    nop
    jr      ra
    addiu   sp, sp, 16
native_phase:
    j       NATIVE_PHASE
    nop
.align 4
skip_ticks:      .byte 0
refresh_status: .byte 0
battle_active:  .byte 0
battle_xa:      .byte 0
'''


def payload():
    code, labels = assemble(ASM, base=BASE, symbols={
        'BATCH': BATCH, 'VSYNC': 0x80018FEC, 'PAD_READ': 0x800113E4,
        'FLIP_AND_WAIT': 0x800112D0, 'DRAW_OTAG': 0x8001A92C,
        'SHOW_PROMPT': PROMPT_BASE,
        'BUILD_TILES': 0x80049C80, 'BUILD_UNIT_FRAMES': 0x80047C5C,
        'NATIVE_PHASE': 0x8004B790, 'NATIVE_CLEANUP': 0x8004A3CC,
        'NATIVE_FADE': 0x80049080, 'NATIVE_SCROLL': 0x8004918C,
        'COPY_ENTRANCE': 0x8004BDF4,
        'NATIVE_XA': 0x800412EC, 'END_XA': 0x800105D4,
        'NATIVE_VOICE_BANK': 0x80041160, 'NATIVE_VOICE': 0x80041284,
        'NATIVE_VOICE_STOP': 0x800412B8,
    })
    if BASE + len(code) > LIMIT:
        raise ValueError('Battle skip exceeds its resident code space')
    return code, labels


def prompt_runs(glyphs):
    """Lay out the proportional font as one-pixel-high solid spans."""
    ink = set()
    pen = PROMPT_X
    for char in PROMPT_TEXT:
        rows, width, advance = glyphs[char]
        ink.update((pen + x, PROMPT_Y + y) for y, row in enumerate(rows)
                   for x in range(width) if row & (0x8000 >> x))
        pen += advance
    shadow = {(x + 1, y + 1) for x, y in ink} - ink

    runs = []
    for foreground, pixels in enumerate((shadow, ink)):
        for y in sorted({y for _, y in pixels}):
            columns = sorted(x for x, row in pixels if row == y)
            start = previous = columns[0]
            for x in columns[1:]:
                if x != previous + 1:
                    runs.append((start, y, previous - start + 1, foreground))
                    start = x
                previous = x
            runs.append((start, y, previous - start + 1, foreground))
    return runs


def prompt_payload(glyphs):
    """Draw the hint without borrowing a texture page or CLUT from battle effects."""
    runs = prompt_runs(glyphs)
    # Each run is one three-word GP0 rectangle preceded by a DMA link.
    stack_size = (0x20 + 16 * len(runs) + 7) & ~7
    code, _ = assemble('''
        ; The early entrance fade and scroll copy the old framebuffer.
        ; Start already works there, but wait for the first arena redraw.
        li      t0, 0x8004b6b4
        beq     ra, t0, prompt_draw
        nop
        li      t0, 0x8004b73c
        bne     ra, t0, prompt_flip
        nop
    prompt_draw:
        addiu   sp, sp, -FRAME
        sw      ra, FRAME - 4(sp)
        addiu   a0, sp, 0x10
        move    t0, a0
        la      t1, runs
        addiu   t6, zero, COUNT
        li      t7, 0x00ffffff
    prompt_span:
        lw      t2, 0(t1)
        addiu   t1, t1, 4
        addiu   t3, t0, 16
        and     t3, t3, t7
        lui     t4, 0x0300
        or      t3, t3, t4
        sw      t3, 0(t0)
        srl     t3, t2, 24
        beqz    t3, prompt_color
        lui     t4, 0x6000       ; opaque black shadow
        li      t4, 0x60f8f8f8   ; white label
    prompt_color:
        sw      t4, 4(t0)
        andi    t3, t2, 0xff
        andi    t5, t2, 0xff00
        sll     t5, t5, 8
        or      t3, t3, t5
        sw      t3, 8(t0)
        srl     t3, t2, 16
        andi    t3, t3, 0xff
        lui     t4, 1
        or      t3, t3, t4
        sw      t3, 12(t0)
        addiu   t6, t6, -1
        bnez    t6, prompt_span
        addiu   t0, t0, 16
        jal     0x8001a92c
        sw      t7, 0(t0)
        jal     0x8001a338
        move    a0, zero
        lw      ra, FRAME - 4(sp)
        addiu   sp, sp, FRAME
    prompt_flip:
        j       0x800112d0
        move    a0, zero
    runs:
    ''', base=PROMPT_BASE, symbols={'FRAME': stack_size, 'COUNT': len(runs)})
    data = code + bytes(channel for run in runs for channel in run)
    if PROMPT_BASE + len(data) > PROMPT_LIMIT:
        raise ValueError('Battle prompt exceeds its resident code space')
    return data


def hook_words(labels):
    def jal(address):
        return 0x0C000000 | ((address >> 2) & 0x3FFFFFF)

    def jump(address):
        return 0x08000000 | ((address >> 2) & 0x3FFFFFF)

    return {
        0x8004B574: (jal(0x8004A16C), jal(labels['battle_enter'])),
        0x8004B754: (jal(0x8004A3CC), jal(labels['battle_leave'])),
        0x8004B59C: (jal(0x8004BDF4), jal(labels['copy_entrance_frame'])),
        0x8004B5F8: (jal(0x8004BDF4), jal(labels['copy_entrance_frame'])),
        0x8004B5A4: (jal(0x80049080), jal(labels['entrance_fade'])),
        0x8004B600: (jal(0x8004918C), jal(labels['entrance_scroll'])),
        0x8004B5C0: (jal(0x800112D0), jal(labels['intro_frame'])),
        0x8004B61C: (jal(0x800112D0), jal(labels['intro_frame'])),
        0x8004B6AC: (jal(0x800112D0), jal(labels['intro_frame'])),
        0x8004B734: (jal(0x800112D0), jal(labels['frame_end'])),
        0x800493B4: (jal(0x80049C80), jal(labels['background_tiles'])),
        0x800493C4: (jal(0x8001A92C), jal(labels['draw'])),
        0x8004B69C: (jal(0x8001A92C), jal(labels['draw'])),
        0x8004B71C: (jal(0x8001A92C), jal(labels['draw'])),
        0x8004B68C: (jal(0x80047C5C), jal(labels['unit_frames'])),
        0x8004B6F4: (jal(0x80047C5C), jal(labels['unit_frames'])),
        0x8004B6E4: (jal(0x8004B790), jal(labels['phase_update'])),
        0x80040280: (0x30C60001, jump(labels['status_window'])),
        0x80040284: (0x10C0000B, 0),
        0x80047F20: (jal(0x80041160), jal(labels['battle_voice_bank'])),
        0x8003C17C: (jal(0x800412EC), jal(labels['battle_xa_start'])),
        0x8003C0D0: (jal(0x80041284), jal(labels['battle_voice'])),
        0x8003C100: (jal(0x80041284), jal(labels['battle_voice'])),
        0x8003C130: (jal(0x800412B8), jal(labels['battle_voice_stop'])),
    }


def patch_exe(exe, labels):
    exe = bytearray(exe)
    records = []
    for address, (original, replacement) in hook_words(labels).items():
        offset = address - 0x80010000 + 0x800
        if struct.unpack_from('<I', exe, offset)[0] != original:
            raise ValueError('Unexpected battle code at 0x%08X' % address)
        struct.pack_into('<I', exe, offset, replacement)
        records.append((address, 4, 'battle animation skip hook'))
    return bytes(exe), records
