"""Press a button, then count breakpoint hits over N frames.
    python tools/gdbpresshits.py <button> <frames> <addr>...
Prints pc -> hits with a sample of ra/a0/a1/v0/s0. Uses the pad hook from gdbdbg."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, BTN

def main():
    btn, frames = sys.argv[1], int(sys.argv[2])
    addrs = [int(a, 16) for a in sys.argv[3:]]
    d = Dbg()
    try:
        for a in addrs:
            d.g.cmd('Z0,%x,4' % a)
        hits = collections.Counter(); sample = {}
        f = 0; held = 4
        while f < frames:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            r = d.regs(); pc = r[37]
            if pc == d.bp:
                f += 1
                if btn != 'none' and held > 0:
                    d.setreg(9, r[9] | BTN[btn]); held -= 1
                continue
            hits[pc] += 1
            sample.setdefault(pc, (r[31], r[4], r[5], r[2], r[16]))
        for a in addrs:
            d.g.cmd('z0,%x,4' % a)
        for pc, c in hits.most_common():
            print('%08x %6d  ra=%08x a0=%08x a1=%08x v0=%08x s0=%08x' % ((pc, c) + sample[pc]))
    finally:
        d.close()

if __name__ == '__main__':
    main()
