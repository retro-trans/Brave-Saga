"""Run the game's battle-card loader 0x8003A7E4(n) on the emulated CPU (from the main loop, like
gdbdbg's grabs) and render what it put into VRAM: pixels (896,256) 256x256 4bpp with the CLUT
row it uploaded to (0,481). Reads SYSDATA.BIN/SSM.GRP from the running disc, so it checks the
built card through the game's own file loader and decompressor.
    python tools/cardprobe.py <n> <out.png>        n = 1-based blob number (1, 2 = conditions)"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gdbdbg import Dbg, STUB

LOADER = 0x8003A7E4


def main():
    n, out = int(sys.argv[1]), sys.argv[2]
    d = Dbg()
    try:
        ds = d.info['drawsync']
        d.g.cmd('Z0,%x,4' % ds)
        while True:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            r = d.regs()
            if r[37] == ds and (r[32] & 5) and 0x80010000 <= r[29] < 0x80200000:
                break
        d.g.cmd('z0,%x,4' % ds)
        regs = d.regs()
        saved = d.g.read(STUB, 8)
        d.g.write(STUB, b'\0' * 8)
        d.g.cmd('Z0,%x,4' % STUB)
        d.setreg(4, n); d.setreg(5, 0); d.setreg(31, STUB); d.setreg(37, LOADER)
        while True:
            d.g.s.sendall(b'$c#63'); d.g._recv_packet()
            if d.regs()[37] == STUB:
                break
        d.g.cmd('z0,%x,4' % STUB)
        d.g.write(STUB, saved)
        for i in list(range(1, 32)) + [33, 34, 37]:
            d.setreg(i, regs[i])
        pix = d.grab(896, 256, 64, 256)
        clut = struct.unpack('<16H', d.grab(0, 481, 16, 1))
    finally:
        d.close()
    from PIL import Image
    im = Image.new('RGB', (256, 256))
    px = im.load()
    for y in range(256):
        for x in range(256):
            b = pix[y * 128 + x // 2]
            v = (b >> 4) if x & 1 else (b & 15)
            c = clut[v]
            px[x, y] = ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3) if v else (40, 70, 40)
    im.save(out)
    print('clut', ' '.join('%04x' % c for c in clut))


if __name__ == '__main__':
    main()
