"""Brave Saga text codec (game's own glyph encoding).

Glyph index g (FONT12.GRP / table at exe 0x80046AF0):
  g < 0x100 and g < 0xF0 ... one byte (0xF0-0xFA are control codes)
  g >= 0x100             ... two bytes: (0x100 - (g >> 8)) , (g & 0xFF)
                             i.e. FF xx = 0x1xx, FE xx = 0x2xx, FD xx = 0x3xx, FC xx = 0x4xx, FB xx = 0x5xx
Control codes seen by the 0x8003D380 renderer:
  F9 xx  newline (xx skipped by the renderer)   FA  wait for button, new page
  F8     wait for button                         F7  delay (uses window +6)
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TAB = None


def table():
    global _TAB
    if _TAB is None:
        d = open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read()
        o = 0x372F0
        t = d[o:o + 1415 * 2].decode('cp932')
        _TAB = t
    return _TAB


def encode_glyph(g):
    if g < 0x100:
        assert g < 0xF7, g
        return bytes([g])
    return bytes([0x100 - (g >> 8), g & 0xFF])


def encode_jp(s):
    t = table()
    out = b''
    for ch in s:
        i = t.find(ch)
        if i < 0:
            raise ValueError('no glyph for %r' % ch)
        out += encode_glyph(i)
    return out


def decode(b, i=0, end=None, ctl=True):
    t = table()
    end = len(b) if end is None else end
    out = []
    while i < end:
        c = b[i]
        if c >= 0xFB:
            g = ((0x100 - c) << 8) | b[i + 1]
            out.append(t[g] if g < len(t) else '{G%03X}' % g)
            i += 2
        elif c >= 0xF7:
            out.append('{%02X}' % c)
            i += 1
        else:
            out.append(t[c])
            i += 1
    return ''.join(out)
