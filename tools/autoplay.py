"""Advance the story: press circle only while a message op runs; stop when no message
starts for <idle> frames (movie playing too long, or a map / battle waiting for input).
    python tools/autoplay.py <max_msgs> <outdir> [idle_frames]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, write_png

MSG = 0x8003B688

def until_msg(d, frames):
    d.g.cmd('Z0,%x,4' % MSG)
    try:
        n = 0
        while n < frames:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            pc = d.regs()[37]
            if pc == MSG:
                return True
            if pc == d.bp:
                n += 1
        return False
    finally:
        d.g.cmd('z0,%x,4' % MSG)

def main():
    mx, out = int(sys.argv[1]), sys.argv[2]
    idle = int(sys.argv[3]) if len(sys.argv) > 3 else 9000
    os.makedirs(out, exist_ok=True)
    d = Dbg()
    try:
        for i in range(mx):
            if not until_msg(d, idle):
                print('no message for %d frames after %d messages' % (idle, i))
                break
            d.wait(40)
            if i % 25 == 0:
                a, b = d.grab(0, 0, 320, 240), d.grab(0, 240, 320, 240)
                write_png(os.path.join(out, 'm%04d.png' % i), 320, 240, a)
            d.press('circle')
        a, b = d.grab(0, 0, 320, 240), d.grab(0, 240, 320, 240)
        write_png(os.path.join(out, 'end_a.png'), 320, 240, a)
        write_png(os.path.join(out, 'end_b.png'), 320, 240, b)
    finally:
        d.close()

if __name__ == '__main__':
    main()
