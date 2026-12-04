"""Native CPU probe of the UI string routine (ui_str): call it on a scratch buffer with a
test string, render the 4bpp result to PNG, then restore memory and registers.
    python tools/ui_probe.py "<text>" [count] [out.png]   (text may mix ASCII and Japanese)"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf
from gdbdbg import Dbg
from PIL import Image

BUF, STR, RET = 0x8000D000, 0x8000DB00, 0x8000DBF0

def main():
    text = sys.argv[1]; count = int(sys.argv[2]) if len(sys.argv) > 2 else 11
    out = sys.argv[3] if len(sys.argv) > 3 else 'work/ui/shots/ui_probe.png'
    data = b''
    for ch in text:
        data += ch.encode('ascii') if ord(ch) < 0x80 else ch.encode('cp932')
    data += b'\0\0'
    payload, labels = vwf.build_payload()
    d = Dbg()
    try:
        d.wait(1)
        regs = d.regs()
        saved = d.g.read(BUF, 0xC00)
        saved_payload = d.g.read(vwf.KBASE, len(payload))
        saved_font = d.g.read(vwf.FONT, vwf.FONT_SIZE)
        try:
            d.g.write(vwf.KBASE, payload)
            d.g.write(vwf.FONT, vwf.font_image())
            d.g.write(BUF, b'\0' * 0x800)
            d.g.write(STR, data)
            d.g.write(RET, b'\0' * 4)
            d.g.cmd('Z0,%x,4' % RET)
            for register, value in ((4, BUF), (5, STR), (6, count), (31, RET), (37, labels['ui_str'])):
                d.setreg(register, value)
            while True:
                d.g.s.sendall(b'$c#63')
                d.g._recv_packet()
                if d.regs()[37] == RET:
                    break
            buf = d.g.read(BUF, 0x800)
        finally:
            d.g.cmd('z0,%x,4' % RET)
            d.g.write(BUF, saved)
            d.g.write(vwf.KBASE, saved_payload)
            d.g.write(vwf.FONT, saved_font)
            for i in list(range(1, 32)) + [33, 34, 37]:
                d.setreg(i, regs[i])
    finally:
        d.close()
    img = Image.new('RGB', (256, 16))
    for y in range(16):
        for x in range(256):
            b = buf[y * 128 + x // 2]
            v = (b >> 4) if x & 1 else (b & 15)
            img.putpixel((x, y), (255, 255, 255) if v else (20, 20, 60))
    img = img.resize((768, 48), Image.NEAREST)
    img.save(out)
    print('ok', out, 'ink px', sum(1 for p in img.getdata() if p[0] == 255) // 9)

if __name__ == '__main__':
    main()
