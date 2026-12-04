"""Log LoadImage / MoveImage / StoreImage calls (RECT at a0) for N frames.
    python tools/gdbrects.py <frames> [out.txt]"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg
FN = {0x8001A5E4: 'LoadImage', 0x8001A6A4: 'MoveImage', 0x8001A644: 'StoreImage'}

def main():
    frames = int(sys.argv[1]); out = []
    d = Dbg()
    try:
        for a in FN: d.g.cmd('Z0,%x,4' % a)
        f = 0
        while f < frames:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            r = d.regs(); pc = r[37]
            if pc == d.bp:
                f += 1; continue
            if pc in FN:
                rc = struct.unpack('<4h', d.g.read(r[4], 8))
                out.append('f%4d %-10s rect=%s a1=%08x a2=%08x ra=%08x' % (f, FN[pc], rc, r[5], r[6], r[31]))
        for a in FN: d.g.cmd('z0,%x,4' % a)
    finally:
        d.close()
    txt = '\n'.join(out)
    if len(sys.argv) > 2: open(sys.argv[2], 'w').write(txt)
    print(txt[-4000:])

if __name__ == '__main__':
    main()
