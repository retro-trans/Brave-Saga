"""English labels for the attack / item info panel (data only).

The panel under the weapon or item list (battle map: Attack / Item) prints its captions
glyph by glyph: tables of {u16 buffer offset, u16 SJIS code} drawn with 0x8003D970
(SJIS -> FONT12 glyph via the table at 0x80046AF0, 16 px wide 1bpp -> 4bpp, 128-byte rows):
  0x800476B4  weapon panel (callers 0x80039B3C, 0x80039CAC), 8 entries:
              row 0: 攻撃 at x 0/12, 射程 at x 72/84;  row 16: ＥＰ at x 0/12, 命中 at x 72/84
  0x800476D4  item panel (caller 0x80039E0C), 6 entries:
              row 0: 残数 at x 72/84;  row 16: 効果 at x 0/12, 範囲 at x 72/84
Values follow at x 32 / 100 (tables 0x800476EC / 0x800476F4), so each caption owns
28 px: the second glyph (16 px wide) is drawn 12 px after the first and overwrites its
columns 12..15.

Data-only fix: FONT12 glyphs 243..255 (0xF3..0xFF) are spare copies of '　' (the SJIS
lookup always finds glyph 0 first, and event text cannot address 0xF3..0xFF as one byte).
Each English caption is composed from the proportional Latin font (tools/fonts/bs_latin.txt,
same rows as ui_str) into a 28x12 strip, cut into two glyphs (cols 0..11 and 12..27), stored
in two spare glyph slots, and the slots get private codes (bytes F0 40+k, not valid SJIS)
in the lookup table; the caption tables then point at those codes. ＥＰ becomes a single
glyph 'EP' followed by '　'.

FONT12 layout (checked against the drawer): glyph = 32 bytes, row 2k = d[4k+3]<<8 | d[4k+2],
row 2k+1 = d[4k+1]<<8 | d[4k], bit 15 = leftmost pixel.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

EXE_BASE = 0x80010000
GLYPH_TAB = 0x80046AF0
WPN_TAB = 0x800476B4
ITEM_TAB = 0x800476D4
FIRST_SLOT = 243
SLOTS = 13
STRIP = 28
BLANK = 0x4081                  # '　' (81 40), glyph 0 = empty cell

# (table, entry index of the first glyph, English)
CAPTIONS = [
    (WPN_TAB, 0, 'Atk'),        # 攻撃 Attack
    (WPN_TAB, 2, 'Rng'),        # 射程 range
    (WPN_TAB, 6, 'Acc'),        # 命中 Accuracy
    # (WPN_TAB, 4) ＥＰ stays the game's own full-width Latin 'ＥＰ' (Fusion 'EP' is 13 px > one 12 px glyph)
    (ITEM_TAB, 0, 'Qty'),       # 残数 number left
    (ITEM_TAB, 2, 'Eff.'),      # 効果 (Effect; 'Effect' is 33 px, strip is 28)
    (ITEM_TAB, 4, 'Area'),      # 範囲
]


def _off(a):
    return a - EXE_BASE + 0x800


def strip_rows(text, glyphs):
    """28-px-wide rows (list of 16 ints, bit 27 = leftmost) for one caption."""
    rows = [0] * 16
    x = 0
    for ch in text:
        cell, w, adv = glyphs[ch]
        assert x + w <= STRIP, (text, x + w)
        for y in range(12):
            rows[y] |= cell[y] << (STRIP - 16 - x) if STRIP - 16 - x >= 0 else cell[y] >> (x + 16 - STRIP)
        x += adv
    return rows


def glyph_bytes(rows16):
    g = bytearray(32)
    for r, v in enumerate(rows16):
        k = r // 2
        if r % 2 == 0:
            g[4 * k + 3], g[4 * k + 2] = v >> 8, v & 0xFF
        else:
            g[4 * k + 1], g[4 * k] = v >> 8, v & 0xFF
    return bytes(g)


def build():
    """Return (glyphs {slot: 32 bytes}, codes {slot: u16 code}, caption entries [(addr, code)])."""
    font = vwf.load_font()
    assert 2 * len(CAPTIONS) <= SLOTS + 1
    glyphs, codes, entries = {}, {}, []
    slot = FIRST_SLOT
    for tab, idx, text in CAPTIONS:
        rows = strip_rows(text, font)
        left = [(v >> 16) << 4 & 0xFFF0 for v in rows]          # cols 0..11
        right = [v & 0xFFFF for v in rows]                      # cols 12..27
        parts = [(left, 0), (right, 1)]
        if not any(right):                                      # fits one glyph
            parts = parts[:1]
            entries.append((tab + 4 * (idx + 1) + 2, BLANK))
        for part, k in parts:
            assert slot < FIRST_SLOT + SLOTS
            glyphs[slot] = glyph_bytes(part)
            codes[slot] = 0xF0 | (0x40 + slot - FIRST_SLOT) << 8   # bytes F0 4x (lhu order)
            entries.append((tab + 4 * (idx + k) + 2, codes[slot]))
            slot += 1
    return glyphs, codes, entries


def patch_exe(exe):
    exe = bytearray(exe)
    _, codes, entries = build()
    tab = [struct.unpack_from('<H', exe, _off(GLYPH_TAB) + 2 * i)[0] for i in range(1415)]
    for slot, code in codes.items():
        assert tab[slot] == 0x4081, (slot, hex(tab[slot]))     # '　' (81 40)
        assert code not in tab[:slot], hex(code)
        struct.pack_into('<H', exe, _off(GLYPH_TAB) + 2 * slot, code)
    for addr, code in entries:
        struct.pack_into('<H', exe, _off(addr), code)
    return bytes(exe), ['panel captions: %s' % ', '.join(c[2] for c in CAPTIONS)]


def patch_font(font):
    font = bytearray(font)
    glyphs, _, _ = build()
    for slot, g in glyphs.items():
        assert not any(font[slot * 32:slot * 32 + 32]), slot
        font[slot * 32:slot * 32 + 32] = g
    return bytes(font)


def preview(path):
    from PIL import Image
    glyphs, _, _ = build()
    img = Image.new('L', (16 * len(glyphs) + 8, 20), 0)
    # each slot in its own 16 px cell
    for n, (slot, g) in enumerate(sorted(glyphs.items())):
        for r in range(16):
            k = r // 2
            v = (g[4 * k + 3] << 8 | g[4 * k + 2]) if r % 2 == 0 else (g[4 * k + 1] << 8 | g[4 * k])
            for x in range(16):
                if v >> (15 - x) & 1:
                    img.putpixel((n * 16 + x, r + 2), 255)
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(path)


if __name__ == '__main__':
    preview(sys.argv[1] if len(sys.argv) > 1 else 'glyphlabels.png')
