"""Localized opening captions and wordmarks within the original PS1 file extents."""

import json
import struct
from pathlib import Path

import tim
import vwf
from masm import assemble

TRANSLATION = Path(__file__).resolve().parents[1] / 'work/translation/en/opening'
FIRST_CALL = 0x801E4404
LAST_CALL = 0x801F4834
PALETTE = 0x801DA69C
STATIC = 0x801CF520
TIMED = 0x801CF3AC
NARRATION_START = 0x801C7CF8
NARRATION_END = 0x801C8148
STARFIELD_BOTTOM_V = (0x801E35F8, 0x801E3610)

# Spare rows in the native 4-bit opening font page at x=896. The
# original tile upload fills these rows with blank glyphs before the opening.
ATLAS_Y = 146
ATLAS_HEIGHT = 72

ASM = '''
opening_font:
    addiu   sp, sp, -0x20
    sw      ra, 0x1c(sp)
    jal     PALETTE
    nop
    jal     0x80011c94
    addiu   a0, zero, 0x2400
    beqz    v0, font_done
    sw      v0, 0x18(sp)
    la      t0, FONT
    la      t8, nybbles
    move    t1, zero
font_glyph:
    andi    t2, t1, 15
    sll     t2, t2, 3
    srl     t3, t1, 4
    sll     t4, t3, 1
    addu    t3, t3, t4
    sll     t3, t3, 9
    addu    t2, t2, t3
    addu    t2, t2, v0
    addiu   t3, zero, 12
font_row:
    lhu     t4, 0(t0)
    addiu   t0, t0, 2
    addiu   t5, t2, 0
    addiu   t6, zero, 4
font_group:
    srl     t7, t4, 11
    andi    t7, t7, 30
    addu    t7, t7, t8
    lhu     t7, 0(t7)
    sll     t4, t4, 4
    sh      t7, 0(t5)
    addiu   t6, t6, -1
    bnez    t6, font_group
    addiu   t5, t5, 2
    addiu   t3, t3, -1
    bnez    t3, font_row
    addiu   t2, t2, 128
    addiu   t1, t1, 1
    sltiu   t2, t1, 96
    bnez    t2, font_glyph
    nop
    la      a0, atlas_rect
    jal     0x8001a5e4
    move    a1, v0
    jal     0x8001a338
    move    a0, zero
    lw      a0, 0x18(sp)
    jal     0x80011d00
    nop
font_done:
    lw      ra, 0x1c(sp)
    addiu   sp, sp, 0x20
    jr      ra
    nop

opening_timed:
    lui     t0, 0x801f
    lw      a3, 0x4c8c(t0)
    nop
    sltiu   t1, a3, 64
    beqz    t1, draw
    nop
    addiu   a3, a3, 2
    b       draw
    sw      a3, 0x4c8c(t0)
opening_static:
    addiu   a3, zero, 64
draw:
    lbu     t0, 0(a0)
    nop
    beqz    t0, empty
    nop
    addiu   sp, sp, -0x530
    sw      ra, 0x52c(sp)
    addiu   t0, sp, 0x10          ; DMA chain: draw mode, glyph sprites, end tag
    addiu   t1, t0, 12
    li      t2, 0x00ffffff
    and     t3, t1, t2
    lui     t4, 0x0200
    or      t3, t3, t4
    sw      t3, 0(t0)
    li      t4, 0xe100000e        ; 4bpp page, VRAM x=896, y=0
    sw      t4, 4(t0)
    lui     t4, 0xe200
    sw      t4, 8(t0)
    la      t9, WIDTHS
    sll     a2, a2, 16
glyph:
    lbu     t3, 0(a0)
    addiu   a0, a0, 1
    beqz    t3, send
    addiu   t3, t3, -32
    beqz    t3, advance           ; a space only advances the pen
    andi    t4, t3, 15
    sll     t4, t4, 4             ; u = column * 16
    srl     t5, t3, 4
    sll     t6, t5, 1
    addu    t5, t5, t6
    sll     t5, t5, 2
    addiu   t5, t5, ATLAS_Y       ; v = row * 12 + atlas top
    sll     t5, t5, 8
    or      t4, t4, t5
    lui     t5, 0x7d00           ; native white CLUT at (0, 500)
    or      t4, t4, t5
    sw      t4, 12(t1)
    addiu   t5, t1, 20
    and     t5, t5, t2
    lui     t6, 0x0400
    or      t5, t5, t6
    sw      t5, 0(t1)
    li      t6, 0x64808080
    sw      t6, 4(t1)
    or      t6, a1, a2
    sw      t6, 8(t1)
    li      t6, 0x000c0010
    sw      t6, 16(t1)
    addiu   t1, t1, 20
advance:
    addu    t3, t3, t9
    lbu     t3, 0(t3)
    addiu   a3, a3, -1
    bgtz    a3, glyph
    addu    a1, a1, t3
send:
    sw      t2, 0(t1)
    jal     0x8001a92c
    move    a0, t0
    jal     0x8001a338           ; DMA must finish before releasing the packet buffer
    move    a0, zero
    lw      ra, 0x52c(sp)
    addiu   sp, sp, 0x530
empty:
    jr      ra
    nop

atlas_rect:
    .half   896, ATLAS_Y, 64, ATLAS_HEIGHT
nybbles:
    .half   0x0000,0x1000,0x0100,0x1100,0x0010,0x1010,0x0110,0x1110
    .half   0x0001,0x1001,0x0101,0x1101,0x0011,0x1011,0x0111,0x1111
'''


def offset(address):
    return address - vwf.EXE_BASE + 0x800


def jal(address):
    return 0x0C000000 | ((address >> 2) & 0x03FFFFFF)


def load_captions():
    return {int(k, 16): v for k, v in json.loads(
        (TRANSLATION / 'captions.en.json').read_text(encoding='ascii')).items()}


def caption_calls(exe):
    """Return (call site, source string, native x/y, typewriter) from the original jal sites."""
    calls = []
    for addr in range(FIRST_CALL, LAST_CALL + 4, 4):
        hi, lo, x, y, call = struct.unpack_from('<5I', exe, offset(addr - 16))
        if call not in (jal(STATIC), jal(TIMED)):
            continue
        assert (hi >> 16, lo >> 16, x >> 16, y >> 16) == (0x3c04, 0x2484, 0x2405, 0x2406)
        low = struct.unpack('<h', struct.pack('<H', lo & 0xffff))[0]
        calls.append((addr, ((hi & 0xffff) << 16) + low, x & 0xffff, y & 0xffff, call == jal(TIMED)))
    return calls


def patch_starfield_uv(exe):
    """Keep the moving starfield clear of the title strip in GRNOP_1.TIM."""
    out = bytearray(exe)
    for address in STARFIELD_BOTTOM_V:
        start = offset(address)
        assert struct.unpack_from('<I', exe, start)[0] == 0x240200FF
        # Rows 240–249 belong to the later, centered title strip.
        struct.pack_into('<I', out, start, 0x240200EF)
    return bytes(out)


def patch_exe(exe):
    calls = caption_calls(exe)
    captions = load_captions()
    assert {src for _, src, _, _, _ in calls} == captions.keys()
    typewriter_sites = {addr for addr, _, _, _, timed in calls if timed}
    assert typewriter_sites == {
        vwf.EXE_BASE + index * 4
        for index, (instruction,) in enumerate(struct.iter_unpack('<I', exe[0x800:]))
        if instruction == jal(TIMED)
    }
    timed_start = ASM.index('opening_timed:')
    atlas_data = ASM.index('atlas_rect:')
    symbols = {
        'FONT': vwf.FONT, 'WIDTHS': vwf.WIDTHS, 'PALETTE': PALETTE,
        'ATLAS_Y': ATLAS_Y, 'ATLAS_HEIGHT': ATLAS_HEIGHT,
    }
    init, init_labels = assemble(ASM[:timed_start] + ASM[atlas_data:],
                                 base=NARRATION_START, symbols=symbols)
    draw, draw_labels = assemble(ASM[timed_start:atlas_data], base=TIMED, symbols=symbols)
    assert NARRATION_START + len(init) <= NARRATION_END and TIMED + len(draw) <= STATIC
    font = vwf.load_font()
    for _, src, x, y, _ in calls:
        text = captions[src]
        assert len(text) <= 64 and x + vwf.text_width(text, font) <= 312 and y + 12 <= 240, (src, text)
    names = {src: text.encode('ascii') + b'\0' for src, text in captions.items()}
    out = bytearray(exe)
    # Reuse the original narration table and typewriter function. The original
    # typewriter has no callers outside the opening. The static renderer does.
    assert struct.unpack_from('<I', exe, offset(TIMED))[0] == 0x27bdffd0
    out[offset(TIMED):offset(STATIC)] = draw.ljust(STATIC - TIMED, b'\0')
    out[offset(NARRATION_START):offset(NARRATION_END)] = init.ljust(
        NARRATION_END - NARRATION_START, b'\0')
    slots = [(NARRATION_START + len(init), NARRATION_END), (TIMED + len(draw), STATIC)]
    for src in captions:
        o = offset(src)
        end = exe.index(0, o) - o + src + 1
        assert end - src > 1 and exe[o] >= 0x81
        if NARRATION_START <= src < NARRATION_END:
            assert (src - NARRATION_START) % 0x30 == 0 and end <= src + 0x30
            assert not any(exe[offset(end):offset(src + 0x30)])
            continue
        end = (end + 3) & ~3
        assert not any(exe[exe.index(0, o):offset(end)])
        slots.append((src, end))
        out[o:offset(end)] = b'\0' * (end - src)
    pointers = {}
    for src, text in sorted(names.items(), key=lambda item: -len(item[1])):
        candidates = [(end - start, i) for i, (start, end) in enumerate(slots) if end - start >= len(text)]
        if not candidates:
            raise ValueError(f'Opening caption {src:08X} exceeds the text pool')
        _, i = min(candidates)
        start, end = slots[i]
        out[offset(start):offset(start) + len(text)] = text
        pointers[src] = start
        slots[i] = (start + len(text), end)

    for addr, src, _, _, timed in calls:
        target = pointers[src]
        struct.pack_into('<II', out, offset(addr - 16),
                         0x3C040000 | ((target + 0x8000) >> 16), 0x24840000 | (target & 0xffff))
        struct.pack_into('<I', out, offset(addr), jal(draw_labels['opening_timed' if timed else 'opening_static']))
    init_sites = [addr for addr in range(0x801E3A6C, 0x801F351C + 4, 4)
                  if struct.unpack_from('<I', exe, offset(addr))[0] == jal(PALETTE)]
    assert len(init_sites) == 12
    for addr in init_sites:
        struct.pack_into('<I', out, offset(addr), jal(init_labels['opening_font']))
    return patch_starfield_uv(out), {'captions': len(captions) - 1, 'call_sites': len(calls),
                                    'code_bytes': len(init) + len(draw), 'starfield_v_max': 239}


def patch_logos(folder):
    """Convert the generated RGBA sheet to the game's two 8-bit variants per wordmark."""
    from PIL import Image
    sheet = Image.open(TRANSLATION / 'logos.png').convert('RGBA')
    width, height = sheet.size
    outputs = {}
    for i in range(11):
        name = f'DMFONT{i:02d}.TIM'
        data = bytearray((Path(folder) / name).read_bytes())
        image = tim.parse(data, 0)
        assert (image['bpp'], image['w'], image['h'], image['end']) == (8, 256, 256, len(data))
        row, col = divmod(i, 3)
        cell = sheet.crop((col * width // 3, row * height // 4,
                           (col + 1) * width // 3, (row + 1) * height // 4))
        bounds = cell.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
        logo = cell.crop(bounds)
        original = Image.frombytes('L', (256, 256), image['data'])
        canvas = Image.new('RGBA', (256, 256))
        for top in (0, 128):
            box = original.crop((0, top, 256, top + 128)).getbbox()
            x0, y0, x1, y1 = box
            logo_width = x1 - x0
            logo_height = min(y1 - y0, round(logo_width * logo.height / logo.width))
            scaled = logo.resize((logo_width, logo_height), Image.Resampling.LANCZOS)
            canvas.paste(scaled, (x0, top + (y0 + y1 - logo_height) // 2))
        quantized = canvas.convert('RGB').quantize(colors=255)
        palette = quantized.getpalette()
        palette += [0] * (765 - len(palette))
        colors = [0]
        for i in range(0, 765, 3):
            red, green, blue = (channel >> 3 for channel in palette[i:i + 3])
            colors.append(0x8000 | red | (green << 5) | (blue << 10))
        struct.pack_into('<256H', data, 20, *colors)
        data[image['data_off']:image['end']] = bytes(
            index + 1 if alpha >= 128 else 0
            for index, alpha in zip(quantized.tobytes(), canvas.getchannel('A').tobytes()))
        outputs[name] = bytes(data)
    return outputs
