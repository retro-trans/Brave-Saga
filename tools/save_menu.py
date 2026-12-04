"""Use the native lab printer for the memory-card progress line."""
import json
from pathlib import Path

from masm import assemble
import menutext
import vwf


TRANSLATION = Path(__file__).resolve().parents[1] / 'work/translation/en/save_menu.en.json'
ADDRESS = 0x801A72C0
END = 0x801A7330
TEXT_X = 27
TIME_X = 228
ORIGINAL = bytes.fromhex('''
    1e00c387 1a00c287 21206000 02000524 1b000624 21384000 d50e070c 00000000
    1a00c287 1c00c387 00000000 21206000 80180400 1c80043c fc74848c 00000000
    21186400 78016424 0000838c 00000000 1000a3af 1a80043c 80e58424 2d000524
    21304000 21380000 9c0f070c 00000000
''')


def payload():
    rows = json.loads(TRANSLATION.read_text(encoding='utf-8'))
    numbered = rows['numbered_progress']
    plain = rows['unnumbered_progress']
    before_number, with_title = numbered.split('%d')
    before_title, ending = with_title.split('%s')
    if ending or plain != '%s':
        raise ValueError('Save progress needs a trailing %s title argument')

    # Native two-digit result, 4 px alignment before digits, and 4 px digit catch-up.
    glyphs = vwf.load_font()
    scenario_rows = menutext.load_rows()
    widths = [vwf.text_width(scenario_rows[i]['en'], glyphs) for i in range(92, 145)]
    width = (vwf.text_width(before_number + before_title, glyphs) + 16 + 3 + 4
             + max(widths))
    if TEXT_X + width > TIME_X:
        raise ValueError('Save progress can overlap the play timer')

    def byte_list(text):
        return ', '.join(str(byte) for byte in menutext.encode(text) + b'\x00\x00')

    code, _ = assemble(f'''
    lh      t0, 0x1c(fp)            # Original scenario-name index after route mapping.
    lui     t1, 0x801C
    lw      t1, 0x74fc(t1)
    sll     t0, t0, 2
    addu    t1, t1, t0
    lw      t1, 0x178(t1)           # Title string from the shared LABOTXT pointer table.
    lh      t0, 0x1e(fp)            # Display episode, which differs on the alternate route.
    lui     a0, %hi(numbered)
    blez    t0, unnumbered
    addiu   a0, a0, %lo(numbered)
    sw      t0, 0x10(sp)
    b       print_line
    sw      t1, 0x14(sp)
unnumbered:
    addiu   a0, a0, plain - numbered
    sw      t1, 0x10(sp)
print_line:
    lh      a2, 0x1a(fp)
    addiu   a1, zero, {TEXT_X}
    jal     0x801C3E70
    move    a3, zero
    b       {END:#x}                # Skip the format data and draw the play timer as usual.
    nop
numbered:
    .byte   {byte_list(numbered)}
plain:
    .byte   {byte_list(plain)}
''', base=ADDRESS)
    if len(code) > len(ORIGINAL):
        raise ValueError('Save progress renderer exceeds its original code space')
    return code.ljust(len(ORIGINAL), b'\x00'), width


def patch(exe):
    offset = ADDRESS - 0x80010000 + 0x800
    if exe[offset:offset + len(ORIGINAL)] != ORIGINAL:
        raise ValueError('Unexpected memory-card progress renderer')
    code, width = payload()
    return (exe[:offset] + code + exe[offset + len(code):],
            [f'memory-card progress line: {width} px of {TIME_X - TEXT_X}'])
