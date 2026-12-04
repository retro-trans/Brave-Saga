"""Run the game's own EXP window (0x8004AEA8) and level-up stats window (0x8004B22C) code on the
emulated CPU with a forced result record, and render their 4bpp text buffers to PNG.
    python tools/lvprobe.py <outdir>
Stops each call at its LoadImage (nothing is uploaded), then restores registers and the record;
the 16 KB buffer the EXP window mallocs is leaked (test sessions only). Main-loop context
(DrawSync entry, like gdbdbg.grab1)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg
from PIL import Image

REC = 0x8019DFA4        # result record: +0 level-up kind, +1 level, +2 EXP, +6 CP, +4.. old stats
BUFPTR = 0x8019BE44 + 0x94   # *(0x8019BED8) = the malloc'd 16 KB text buffer
LOADIMAGE = 0x8001A5E4
PAL = [(16, 16, 48)] + [(255, 255, 255)] * 15


def stop_main(d):
    ds = d.info['drawsync']
    d.g.cmd('Z0,%x,4' % ds)
    while True:
        d.g.s.sendall(b'$c#63'); d.g._recv_packet()
        r = d.regs()
        if r[37] == ds and (r[32] & 5) and 0x80010000 <= r[29] < 0x80200000:
            break
    d.g.cmd('z0,%x,4' % ds)


def call(d, entry, s1, ret_ra):
    regs = d.regs()
    d.setreg(17, s1); d.setreg(31, 0x8000DBF0); d.setreg(37, entry)
    d.g.cmd('Z0,%x,4' % LOADIMAGE)
    while True:
        d.g.s.sendall(b'$c#63'); d.g._recv_packet()
        r = d.regs()
        if r[37] == LOADIMAGE and r[31] == ret_ra:
            break
    d.g.cmd('z0,%x,4' % LOADIMAGE)
    for i in list(range(1, 32)) + [33, 34, 37]:
        d.setreg(i, regs[i])


def render(buf, h, path):
    img = Image.new('RGB', (256, h))
    for y in range(h):
        for x in range(256):
            b = buf[y * 128 + x // 2]
            img.putpixel((x, y), PAL[(b >> 4) if x & 1 else (b & 15)])
    img.resize((768, h * 3), Image.NEAREST).save(path)


def main():
    out = sys.argv[1]
    d = Dbg()
    try:
        stop_main(d)
        saved = d.g.read(REC, 0x40)
        rec = bytearray(saved)
        rec[0] = 1; rec[1] = 7; rec[2:4] = struct.pack('<H', 35)
        d.g.write(REC, bytes(rec))
        call(d, 0x8004AEA8, REC, 0x8004AFD8)
        buf = d.g.read(struct.unpack('<I', d.g.read(BUFPTR, 4))[0], 0x4000)
        render(buf, 48, os.path.join(out, 'v070_probe_exp.png'))
        for kind in (1, 2):
            rec[0] = kind
            d.g.write(REC, bytes(rec))
            call(d, 0x8004B228, REC, 0x8004B460)
            buf = d.g.read(struct.unpack('<I', d.g.read(BUFPTR, 4))[0], 0x4000)
            render(buf, 128, os.path.join(out, ('v070_probe_stats_atk.png', 'v070_probe_stats_power.png')[kind - 1]))
        d.g.write(REC, saved)
    finally:
        d.close()
    print('ok')


if __name__ == '__main__':
    main()
