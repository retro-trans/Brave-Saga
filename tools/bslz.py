"""LZ codec of the game's decompressor 0x80014BAC (map backgrounds in TMAP/EMAP .GRP members).

Stream: u32 output size, then 32-bit little-endian words shared by three lazy readers
  - flag bits   (MSB first, a new word when the 32 bits are used up)
  - literal bytes (a word gives 4 bytes, low byte first)
  - 16-bit tokens (a word gives 2 tokens, low half first)
Each reader fetches its next word from the common stream only when it needs one.

Commands (flag bits):
  0          literal byte
  1 0        byte b (literal reader) -> offset b - 256 (-256..-1); 2 bits n:
             n < 3: length n + 2;  n == 3: length 5 + extension
  1 1        token t: offset (t | 0xE000) as s16 (-8192..-1), k = t >> 13;
             k < 7: length k + 3;  k == 7: length 10 + extension
  extension: count c of 1-bits ended by a 0-bit; if c: length += 1 + getbits(c)
Copies are byte by byte (overlap allowed).

    python tools/bslz.py d <in> <out>        decompress (input starts with the size word)
    python tools/bslz.py c <in> <out>        compress
"""
import struct
import sys


def decompress(src, pos=0):
    size = struct.unpack_from('<I', src, pos)[0]
    p = [pos + 4]
    out = bytearray()

    def word():
        w = struct.unpack_from('<I', src, p[0])[0] if p[0] + 4 <= len(src) else \
            int.from_bytes(src[p[0]:p[0] + 4].ljust(4, b'\0'), 'little')
        p[0] += 4
        return w

    fb = [0, 0]          # bits, count
    lb = [0, 0]          # literal word, bytes left
    tb = [0, 0]          # token word, tokens left

    def bit():
        if fb[1] == 0:
            fb[0] = word()
            fb[1] = 32
        fb[1] -= 1
        b = fb[0] >> 31
        fb[0] = (fb[0] << 1) & 0xFFFFFFFF
        return b

    def bits(n):
        v = 0
        for _ in range(n):
            v = (v << 1) | bit()
        return v

    def byte():
        if lb[1] == 0:
            lb[0] = word()
            lb[1] = 4
        lb[1] -= 1
        b = lb[0] & 0xFF
        lb[0] >>= 8
        return b

    def token():
        if tb[1] == 0:
            tb[0] = word()
            tb[1] = 2
        tb[1] -= 1
        t = tb[0] & 0xFFFF
        tb[0] >>= 16
        return t

    while len(out) < size:
        if bit() == 0:
            out.append(byte())
            continue
        if bit() == 0:
            off = byte() - 256
            n = bits(2)
            ext = n == 3
            ln = n + 2
        else:
            t = token()
            off = (t | 0xE000) - 0x10000
            k = t >> 13
            ext = k == 7
            ln = k + 3
        if ext:
            c = 0
            while bit():
                c += 1
            if c:
                ln += 1 + bits(c)
        s = len(out) + off
        assert s >= 0, 'bad offset'
        for i in range(ln):
            out.append(out[s + i])
    return bytes(out[:size]), p[0]


class _Writer:
    """Interleave the three readers' words in the order the decoder fetches them."""

    def __init__(self):
        self.words = []          # list of [value]
        self.f = None            # [slot, nbits]
        self.l = None            # [slot, nbytes]
        self.t = None            # [slot, ntok]

    def _slot(self):
        self.words.append(0)
        return len(self.words) - 1

    def bit(self, b):
        if self.f is None or self.f[1] == 32:
            self.f = [self._slot(), 0]
        if b:
            self.words[self.f[0]] |= 1 << (31 - self.f[1])
        self.f[1] += 1

    def bits(self, v, n):
        for i in range(n - 1, -1, -1):
            self.bit((v >> i) & 1)

    def byte(self, b):
        if self.l is None or self.l[1] == 4:
            self.l = [self._slot(), 0]
        self.words[self.l[0]] |= b << (8 * self.l[1])
        self.l[1] += 1

    def token(self, t):
        if self.t is None or self.t[1] == 2:
            self.t = [self._slot(), 0]
        self.words[self.t[0]] |= t << (16 * self.t[1])
        self.t[1] += 1


def _ext_bits(w, e):
    """Extension code for e extra length (e >= 0): c ones, a zero, c bits."""
    if e == 0:
        w.bit(0)
        return
    # length += 1 + v with v < 2^c  ->  v = e - 1; choose smallest c with v < 2^c
    v = e - 1
    c = max(1, v.bit_length())
    for _ in range(c):
        w.bit(1)
    w.bit(0)
    w.bits(v, c)


def _ext_cost(e):
    if e == 0:
        return 1
    c = max(1, (e - 1).bit_length())
    return 2 * c + 1


MAXLEN = 10 + 1 + (1 << 16)


def compress(data, max_chain=48):
    w = _Writer()
    n = len(data)
    heads = {}
    prev = [-1] * n
    i = 0

    def insert(j):
        if j + 3 <= n:
            k = data[j:j + 3]
            prev[j] = heads.get(k, -1)
            heads[k] = j

    while i < n:
        best_len, best_off = 0, 0
        if i + 3 <= n:
            j = heads.get(data[i:i + 3], -1)
            chain = 0
            lim = min(n - i, 4096)
            while j >= 0 and i - j <= 8192 and chain < max_chain:
                if data[j + best_len:j + best_len + 1] == data[i + best_len:i + best_len + 1] or best_len == 0:
                    ln = 0
                    while ln < lim and data[j + ln] == data[i + ln]:
                        ln += 1
                    if ln > best_len:
                        best_len, best_off = ln, i - j
                        if ln == lim:
                            break
                j = prev[j]
                chain += 1
        # short form also covers len 2 at distance <= 256
        if best_len < 3 and i >= 1:
            for d in range(1, min(256, i) + 1):
                if data[i - d:i - d + 2] == data[i:i + 2] and i + 2 <= n:
                    best_len, best_off = 2, d
                    break
        if best_len >= 2 and not (best_len == 2 and best_off > 256):
            ln, off = best_len, best_off
            w.bit(1)
            if off <= 256:
                w.bit(0)
                w.byte(256 - off)
                if ln < 5:
                    w.bits(ln - 2, 2)
                else:
                    w.bits(3, 2)
                    _ext_bits(w, ln - 5)
            else:
                assert ln >= 3
                w.bit(1)
                t = (0x10000 - off) & 0x1FFF
                if ln < 10:
                    w.token(t | ((ln - 3) << 13))
                else:
                    w.token(t | (7 << 13))
                    _ext_bits(w, ln - 10)
            for j in range(i, i + ln):
                insert(j)
            i += ln
        else:
            w.bit(0)
            w.byte(data[i])
            insert(i)
            i += 1
    return struct.pack('<I', n) + b''.join(struct.pack('<I', x) for x in w.words)


def main():
    cmd, a, b = sys.argv[1:4]
    d = open(a, 'rb').read()
    if cmd == 'd':
        open(b, 'wb').write(decompress(d)[0])
    else:
        c = compress(d)
        assert decompress(c)[0] == d
        open(b, 'wb').write(c)
        print(len(d), '->', len(c))


if __name__ == '__main__':
    main()
