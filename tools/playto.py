"""Advance the story (circle on each message, like autoplay.py) until the game executes <addr>,
then take a screenshot every <step> frames for <n> shots without pressing anything.
    python tools/playto.py <addr> <outdir> [n=10] [step=40] [max_msgs=600]
Example: 8003A7E4 = battle start card loader (victory condition, docs/MENUS.md section 8)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, write_png

MSG = 0x8003B688


def main():
    addr, out = int(sys.argv[1], 16), sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    mx = int(sys.argv[5]) if len(sys.argv) > 5 else 600
    os.makedirs(out, exist_ok=True)
    d = Dbg()
    hit = [False]

    def frames(k, buttons=0):
        # k pad frames; stops early (returns False) when addr executes
        n = 0
        while n < k:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            r = d.regs()
            if r[37] == addr:
                hit[0] = True
                return False
            if r[37] == d.bp:
                n += 1
                if buttons:
                    d.setreg(9, r[9] | buttons)
        return True

    try:
        d.g.cmd('Z0,%x,4' % addr)
        for i in range(mx):
            d.g.cmd('Z0,%x,4' % MSG)
            while True:
                d.g.s.sendall(b'$c#63'); d.g._recv_packet()
                pc = d.regs()[37]
                if pc in (MSG, addr):
                    break
            d.g.cmd('z0,%x,4' % MSG)
            if pc == addr:
                hit[0] = True
            if hit[0] or not frames(40) or not frames(4, 0x2000) or not frames(4):
                print('hit %08x after %d messages, a0=%d' % (addr, i, d.regs()[4]))
                break
        d.g.cmd('z0,%x,4' % addr)
        if hit[0]:
            for k in range(n):
                d.wait(step)
                write_png(os.path.join(out, 'p%02d.png' % k), 320, 240, d.grab(0, 0, 320, 240))
    finally:
        d.close()


if __name__ == '__main__':
    main()
