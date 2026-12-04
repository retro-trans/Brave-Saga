"""Find full-screen cards (chapter title, victory condition): play forward pressing circle
whenever a message is shown, log large LoadImage uploads (w*h >= 4096 halfwords, not movie
strips) with their RAM source, and save a screenshot every 60 frames while no message is
shown.  python tools/cardtrace.py <frames> <outdir>"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, write_png
LOADIMG, MSG = 0x8001A5E4, 0x8003B688

def main():
    frames, out = int(sys.argv[1]), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = Dbg(); log = []; last_msg = -999; press = 0
    try:
        d.g.cmd('Z0,%x,4' % LOADIMG); d.g.cmd('Z0,%x,4' % MSG)
        f = 0
        while f < frames:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            r = d.regs(); pc = r[37]
            if pc == MSG:
                if f - last_msg > 1:
                    log.append('f%d message' % f)
                last_msg = f
                continue
            if pc == LOADIMG:
                x, y, w, h = struct.unpack('<4h', d.g.read(r[4], 8))
                if w * h >= 4096 and (w, h) != (24, 240):
                    log.append('f%d LoadImage (%d,%d,%d,%d) src=%08x ra=%08x' % (f, x, y, w, h, r[5], r[31]))
                continue
            if pc == d.bp:
                f += 1
                if f - last_msg <= 2:           # message on screen: advance it
                    press += 1
                    if press % 40 < 4:
                        d.setreg(9, r[9] | 0x2000)
                elif f % 60 == 0:
                    write_png(os.path.join(out, 'f%05d.png' % f), 320, 240, d.grab(0, 0, 320, 240))
        d.g.cmd('z0,%x,4' % LOADIMG); d.g.cmd('z0,%x,4' % MSG)
    finally:
        d.close()
    open(os.path.join(out, 'log.txt'), 'w').write('\n'.join(log))
    print(len(log), 'log lines')

if __name__ == '__main__':
    main()
