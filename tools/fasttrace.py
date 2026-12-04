"""Faster story tracer than cardtrace.py: the game runs free except at the message op and at
LoadImage (no per-frame stop). Circle is pressed (through the pad hook) every <every>th message
frame; uploads >= 1024 halfwords are logged with their source and caller; a screenshot is taken
every <shot_s> seconds of wall time while no message is on screen.
    python tools/fasttrace.py <seconds> <outdir> [every=30] [shot_s=2] [stop_ra=<hex>]
Stops after <seconds>, or (stop_ra) right after an upload from that caller, leaving the game
paused-free (breakpoints removed)."""
import os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, write_png

LOADIMG, MSG = 0x8001A5E4, 0x8003B688


def main():
    secs, out = float(sys.argv[1]), sys.argv[2]
    every = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    shot_s = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
    stop_ra = int(sys.argv[5], 16) if len(sys.argv) > 5 else None
    os.makedirs(out, exist_ok=True)
    d = Dbg()
    d.g.cmd('z0,%x,4' % d.bp)          # no per-frame stop
    log = []
    t0 = time.time()
    last_msg = 0.0
    last_shot = 0.0
    nmsg = 0
    nshot = 0
    try:
        d.g.cmd('Z0,%x,4' % LOADIMG)
        d.g.cmd('Z0,%x,4' % MSG)
        import socket
        while time.time() - t0 < secs:
            d.g.s.sendall(b'$c#63')
            d.g.s.settimeout(shot_s)
            try:
                d.g._recv_packet()
                timed_out = False
            except socket.timeout:
                d.g.s.sendall(b'')
                d.g.s.settimeout(120)
                d.g._recv_packet()
                timed_out = True
            d.g.s.settimeout(120)
            r = d.regs()
            pc = r[37]
            now = time.time() - t0
            if timed_out:
                if now - last_msg > 1.5 and now - last_shot > shot_s:
                    d.g.cmd('z0,%x,4' % LOADIMG)
                    d.g.cmd('z0,%x,4' % MSG)
                    nshot += 1
                    write_png(os.path.join(out, 's%04d_%05d.png' % (nshot, int(now))), 320, 240, d.grab(0, 0, 320, 240))
                    last_shot = now
                    d.g.cmd('Z0,%x,4' % LOADIMG)
                    d.g.cmd('Z0,%x,4' % MSG)
                continue
            if pc == MSG:
                if now - last_msg > 1.0:
                    log.append('%7.1fs message' % now)
                last_msg = now
                nmsg += 1
                if nmsg % every == 0:
                    d.g.cmd('z0,%x,4' % MSG)
                    d.g.cmd('Z0,%x,4' % d.bp)
                    d.g.cmd('z0,%x,4' % LOADIMG)
                    d.press('circle', 3)
                    d.g.cmd('z0,%x,4' % d.bp)
                    d.g.cmd('Z0,%x,4' % LOADIMG)
                    d.g.cmd('Z0,%x,4' % MSG)
                continue
            if pc == LOADIMG:
                x, y, w, h = struct.unpack('<4h', d.g.read(r[4], 8))
                if w * h >= 1024 and h > 4 and (w, h) != (24, 240):
                    log.append('%7.1fs LoadImage (%d,%d,%d,%d) src=%08x ra=%08x' % (now, x, y, w, h, r[5], r[31]))
                    if stop_ra is not None and r[31] == stop_ra:
                        break
                if now - last_msg > 1.5 and now - last_shot > shot_s:
                    d.g.cmd('z0,%x,4' % LOADIMG)
                    d.g.cmd('z0,%x,4' % MSG)
                    nshot += 1
                    write_png(os.path.join(out, 's%04d_%05d.png' % (nshot, int(now))), 320, 240, d.grab(0, 0, 320, 240))
                    write_png(os.path.join(out, 's%04d_%05d_b.png' % (nshot, int(now))), 320, 240, d.grab(0, 240, 320, 240))
                    last_shot = now
                    d.g.cmd('Z0,%x,4' % LOADIMG)
                    d.g.cmd('Z0,%x,4' % MSG)
        d.g.cmd('z0,%x,4' % LOADIMG)
        d.g.cmd('z0,%x,4' % MSG)
    finally:
        open(os.path.join(out, 'log.txt'), 'a').write('\n'.join(log) + '\n')
        d.close()
    print(len(log), 'log lines', nmsg, 'msg frames', nshot, 'shots')


if __name__ == '__main__':
    main()
