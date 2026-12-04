"""Brave Saga (SLPS-01756) event-script (EVD) bytecode parser.

Interpreter: dispatch loop 0x8003AD70, jump table 0x8003ADA8 (ops 0x00-0x7B),
context struct 0x80197A94 (+0x0C = PC).  Execution of an EVENTnnn.EVD file
starts at offset 0 (op 0x10 loads the file and sets PC = buffer start).
Besides offset 0, code is entered through script pointers stored by ops
3B/3E (actor talk scripts, run via 0x8003AD3C), 58/61/62/63 (resume PC at
ctx+8), 64/65/66 (minigame/battle callbacks, also run via 0x8003AD3C).

    python tools/evd.py check [dir...]        parse every EVENTGRP + BEVTGRP file
    python tools/evd.py dump <file> [out.txt] disassembly listing (UTF-8 file)

All relative offsets are signed 16-bit little endian, relative to the byte
right after the offset field (unless noted).  See docs/evd_format.md.
"""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bscodec  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTGRP = os.path.join(ROOT, 'work', 'source', 'grp', 'EVENTGRP')
BEVTGRP = os.path.join(ROOT, 'work', 'source', 'grp', 'BEVTGRP')

MSG = 'msg'      # variable length: text until 0xFA (FB-FF xx pairs, F9 xx)

# op: (operand length | MSG, name, handler, flow)
# flow: None = falls through; 'end' = never falls through.
# Jump / pointer operands are described in JUMPS below.
OPS = {
    0x00: (0, 'ret', 0x8003AF98, 'end'),       # pop call stack; empty stack -> script ends (re-runs itself)
    0x01: (2, 'jmp rel16', 0x8003AFFC, 'end'),
    0x02: (3, 'loop cnt8,rel16', 0x8003B01C, None),   # jump back cnt-1 times (counter ctx+0x19/1A)
    0x03: (2, 'call rel16', 0x8003B068, None),        # push return, max depth: ctx+0x10..
    0x04: (1, 'wait frames8', 0x8003B0A0, None),
    0x05: (0, 'halt (yield, re-run forever)', 0x8003B0D4, 'end'),
    0x06: (2, 'flag set16', 0x8003B0E0, None),
    0x07: (2, 'flag clr16', 0x8003B114, None),
    0x08: (4, 'if flag16 set jmp rel16', 0x8003B148, None),
    0x09: (4, 'if flag16 clr jmp rel16', 0x8003B1A0, None),
    0x0A: (3, 'wait flag16 == b', 0x8003B1F8, None),  # compares bit with operand byte 1 (sic)
    0x0B: (2, 'var[b] = b', 0x8003B268, None),
    0x0C: (2, 'var[b] += s8 (clamp 0..255)', 0x8003B284, None),
    0x0D: (4, 'if var[b]==b jmp rel16', 0x8003B2CC, None),
    0x0E: (4, 'if var[b]!=b jmp rel16', 0x8003B2FC, None),
    0x0F: (4, 'if var[b]>=b jmp rel16', 0x8003B32C, None),
    0x10: (1, 'goto event file b (EVENTbbb.EVD)', 0x8003B360, 'end'),
    0x11: (1, 'load b mode0 [e444] (map/bgm?)', 0x8003B3B4, None),
    0x12: (1, 'load b mode1 [e444] (map/bgm?)', 0x8003B400, None),
    0x13: (2, 'fade? a,b (waits)', 0x8003B44C, None),
    0x14: (2, 'fade? a,b (waits)', 0x8003B4A8, None),
    0x15: (5, 'fade/colour? 5b (waits)', 0x8003B508, None),
    0x16: (6, 'fade/colour? 6b (waits)', 0x8003B57C, None),
    0x17: (0, 'msg window close/reset 0', 0x8003B5E8, None),
    0x18: (0, 'msg window close/reset 1', 0x8003B610, None),
    0x19: (0, 'msg window mode 0 [d57c]', 0x8003B638, None),
    0x1A: (0, 'msg window mode 1 [d57c]', 0x8003B658, None),
    0x1B: (0, 'msg state reset', 0x8003B678, None),
    0x1C: (MSG, 'msg (text..FA)', 0x8003B688, None),
    0x1D: (0, 'choice enable (next msg has cursor)', 0x8003B6F8, None),
    0x1E: (3, 'if choice==b jmp rel16', 0x8003B728, None),
    0x1F: (3, 'portrait/name? u16,b [cef0]', 0x8003B75C, None),
    0x20: (0, 'portrait off? [d0d4]', 0x8003B794, None),
    0x21: (3, 'wait cond b,b,b [f1f8]', 0x8003B7B4, None),
    0x22: (0, 'wait (801993a0 busy)', 0x8003B7FC, None),
    0x23: (2, 'scroll s8,s8 (yield)', 0x8003B81C, None),
    0x24: (2, 'unknown b,b [12c44]', 0x8003B84C, None),
    0x25: (1, 'unknown b [12ba8]', 0x8003B878, None),
    0x26: (5, 'actor create? 5b [12d54]', 0x8003B8A0, None),
    0x27: (1, 'actor delete? b [12cf4]', 0x8003B8E8, None),
    0x28: (2, 'actor wait b,b [14488]', 0x8003B910, None),
    0x29: (3, 'actor wait b,b,b [143a8]', 0x8003B960, None),
    0x2A: (1, 'actor wait b [144f0]', 0x8003B9B4, None),
    0x2B: (1, 'actor wait b [144f0] (=2A)', 0x8003B9B4, None),
    0x2C: (3, 'actor move? b,s8,s8 [13e7c]', 0x8003BA04, None),
    0x2D: (2, 'unknown b,b [4181c]', 0x8003BA34, None),
    0x2E: (1, 'unknown b [417d8]', 0x8003BA60, None),
    0x2F: (5, 'unknown 5b [41904]', 0x8003BA9C, None),
    0x30: (2, 'unknown b,b [41ca8]', 0x8003BAF4, None),
    0x31: (2, 'wait b,b [41ce4]', 0x8003BB20, None),
    0x32: (3, 'unknown b,b,b [41d58]', 0x8003BB74, None),
    0x33: (2, 'actor dir? b,b [13ee0]', 0x8003BBA4, None),
    0x34: (3, 'wait b,b,b [41bf8]', 0x8003BBD0, None),
    0x35: (1, 'wait b [41db4 0]', 0x8003BC24, None),
    0x36: (1, 'wait b [41db4 1]', 0x8003BC74, None),
    0x37: (3, 'unknown b,s8,s8 [41de4]', 0x8003BCC4, None),
    0x38: (1, 'end event b (mode 8; PC not advanced)', 0x8003BCF4, 'end'),
    0x39: (3, 'unknown b,s8,s8 [eba0]', 0x8003BD1C, None),
    0x3A: (1, 'actor list n (followed by n 3B records)', 0x8003BD4C, None),
    0x3B: (6, 'actor rec b,b,b,b,ptr16', 0x8003BDC8, None),
    0x3C: (0, 'wait/fade [a698]', 0x8003BE50, None),
    0x3D: (0, 'yield to field (resume ctx+8)', 0x8003BEF0, None),
    0x3E: (3, 'actor b script ptr16', 0x8003BF28, None),
    0x3F: (0, 'yield [13f48]', 0x8003BF64, None),
    0x40: (1, 'unknown b (+flag 0x800+b) [41e20]', 0x8003BF84, None),
    0x41: (1, 'unknown b [41e20]', 0x8003BFC8, None),
    0x42: (1, 'unknown b [40ef4]', 0x8003BFF4, None),
    0x43: (0, 'unknown [41040]', 0x8003C01C, None),
    0x44: (0, 'unknown [410e4]', 0x8003C03C, None),
    0x45: (0, 'unknown [412b8]', 0x8003C05C, None),
    0x46: (3, 'unknown b,u16 [41160]', 0x8003C084, None),
    0x47: (1, 'unknown b [41284 1]', 0x8003C0B8, None),
    0x48: (1, 'unknown b [41284 0]', 0x8003C0E8, None),
    0x49: (1, 'unknown b [412b8]', 0x8003C118, None),
    0x4A: (3, 'unknown b,b,b (wait) [412ec]', 0x8003C148, None),
    0x4B: (0, 'wait [10a58]', 0x8003C198, None),
    0x4C: (2, 'if [10a58] jmp rel16', 0x8003C1D4, None),
    0x4D: (1, 'unknown b [41388]', 0x8003C220, None),
    0x4E: (1, 'unknown b [12b28]', 0x8003C248, None),
    0x4F: (3, 'unknown b,u16 [41e40]', 0x8003C27C, None),
    0x50: (2, 'copy 0x38-byte record b<-b (8003358C table)', 0x8003C2B0, None),
    0x51: (2, 'u16 @80037F8E += s16 (money?)', 0x8003C304, None),
    0x52: (2, 'byte @80037FBF+b += s8, 0..99 (item?)', 0x8003C35C, None),
    0x53: (1, 'byte @80037F8C += s8, 0..100', 0x8003C3AC, None),
    0x54: (6, 'switch3 rel16,rel16,rel16', 0x8003C3F4, 'end'),
    0x55: (0, 'end event if [a930]==0', 0x8003C470, None),
    0x56: (0, 'end event (mode 8)', 0x8003C4CC, 'end'),
    0x57: (1, 'fade/scene b [a698] (wait)', 0x8003C4E4, None),
    0x58: (34, 'battle? setup ptr16 + 8 x (59 b b b)', 0x8003C538, None),
    0x59: (0, 'nop (record marker for 58)', 0x8003C604, None),
    0x5A: (1, 'unknown b (yield)', 0x8003C60C, None),
    0x5B: (2, 'wait s8,b [f470]', 0x8003C640, None),
    0x5C: (3, 'wait s8,b,b [f50c]', 0x8003C684, None),
    0x5D: (12, 'unknown b,b,s16 x5 [14750,4830c]', 0x8003C6D8, None),
    0x5E: (1, 'unknown b [147e8]', 0x8003C750, None),
    0x5F: (1, 'unknown b [42174]', 0x8003C778, None),
    0x60: (1, 'swap/clear 8-word table b', 0x8003C7A0, None),
    0x61: (2, 'set resume ptr16 (ctx+8)', 0x8003C804, None),
    0x62: (2, 'set resume ptr16 (ctx+8) (=61)', 0x8003C804, None),
    0x63: (2, 'set resume ptr16 (ctx+8) (=61)', 0x8003C804, None),
    0x64: (5, 'set callback u16,b,ptr16 [48b38]', 0x8003C828, None),
    0x65: (2, 'set callback ptr16 [48ba0]', 0x8003C86C, None),
    0x66: (3, 'set callback b,ptr16 [48bcc]', 0x8003C8A4, None),
    0x67: (0, 'yield [48c20]', 0x8003C8E0, None),
    0x68: (0, 'yield [48c4c]', 0x8003C900, None),
    0x69: (5, 'unknown b,u32 [48bf4]', 0x8003C920, None),
    0x6A: (2, 'unknown b,b (yield) [48c5c]', 0x8003C950, None),
    0x6B: (2, 'unknown s8,s8 [47bf0 0]', 0x8003C97C, None),
    0x6C: (7, 'unknown b,b,b,u32 [48050]', 0x8003C9AC, None),
    0x6D: (1, 'unknown b [48440 0]', 0x8003C9E4, None),
    0x6E: (13, 'unknown b,b,b,u32,s16 x3 [48050,4830c]', 0x8003CA10, None),
    0x6F: (3, 'unknown b,b,b [4821c]', 0x8003CA7C, None),
    # 70 b n: runs the NEXT op (always a 13/14/15/16 fade op) once via a nested
    # dispatcher call, i.e. starts it without waiting, then skips it
    # (n<2: +3, n==2: +6, n>2: +7 = that op's full size).  For parsing, 70 is
    # 2 operand bytes and the fade op that follows is an ordinary op.
    0x70: (2, 'start next fade op w/o waiting b,n', 0x8003CAAC, None),
    0x71: (4, 'switch [48ca4]: 1->rel16a 2->rel16b', 0x8003CB18, None),
    0x72: (2, 'unknown s8,s8 [47bf0 1]', 0x8003CB78, None),
    0x73: (3, 'portrait? u16,b + [d0e4]', 0x8003CBA8, None),
    0x74: (1, 'unknown b (yield) [48be4]', 0x8003CBE8, None),
    0x75: (6, 'unknown b,b,u32 [4858c]', 0x8003CC10, None),
    0x76: (1, 'unknown b [48440 1]', 0x8003CC44, None),
    0x77: (12, 'unknown b,b,u32,s16 x3 [4858c,4830c]', 0x8003CC70, None),
    0x78: (3, 'unknown b,b,b [48470]', 0x8003CCD8, None),
    0x79: (4, 'loop idx8,cnt8,rel16', 0x8003CD08, None),
    0x7A: (5, 'unknown b,u32 [48608]', 0x8003CD50, None),
    0x7B: (2, 'if [4abe4] jmp rel16', 0x8003CD80, None),
}

# op -> list of (field offset within operands, base offset within operands, kind)
# target = op_off + 1 + base + s16(operands[field:field+2]); kind 'jmp' or 'ptr'
JUMPS = {
    0x01: [(0, 2, 'jmp')],
    0x02: [(1, 3, 'jmp')],
    0x03: [(0, 2, 'call')],
    0x08: [(2, 4, 'jmp')],
    0x09: [(2, 4, 'jmp')],
    0x0D: [(2, 4, 'jmp')],
    0x0E: [(2, 4, 'jmp')],
    0x0F: [(2, 4, 'jmp')],
    0x1E: [(1, 3, 'jmp')],
    0x3B: [(4, 6, 'ptr')],
    0x3E: [(1, 3, 'ptr')],
    0x4C: [(0, 2, 'jmp')],
    0x54: [(0, 2, 'jmp'), (2, 4, 'jmp'), (4, 6, 'jmp')],
    0x58: [(0, 2, 'ptr')],
    0x61: [(0, 2, 'ptr')],
    0x62: [(0, 2, 'ptr')],
    0x63: [(0, 2, 'ptr')],
    0x64: [(3, 5, 'ptr')],
    0x65: [(0, 2, 'ptr')],
    0x66: [(1, 3, 'ptr')],
    0x71: [(0, 2, 'jmp'), (2, 4, 'jmp')],
    0x79: [(2, 4, 'jmp')],
    0x7B: [(0, 2, 'jmp')],
}


class Op:
    __slots__ = ('off', 'op', 'end', 'text', 'targets', 'err')

    def __init__(self, off, op, end, text=None, targets=(), err=None):
        self.off = off          # offset of opcode byte
        self.op = op
        self.end = end          # offset just past the op (exclusive)
        self.text = text        # (text_start, text_end_incl_FA) for 0x1C
        self.targets = list(targets)   # [(kind, target_offset)]
        self.err = err

    @property
    def size(self):
        return self.end - self.off

    def operands(self, data):
        return data[self.off + 1:self.end]

    def __repr__(self):
        return 'Op(%04X %02X len=%d)' % (self.off, self.op, self.size)


def s16(data, i):
    return struct.unpack_from('<h', data, i)[0]


def msg_end(data, i):
    """i = first text byte.  Returns offset of the terminating 0xFA, or -1."""
    n = len(data)
    while i < n:
        c = data[i]
        if c == 0xFA:
            return i
        if c >= 0xFB or c == 0xF9:
            i += 2
        else:
            i += 1
    return -1


def decode_op(data, off):
    """Decode one op at off.  Returns Op (err set if undecodable)."""
    n = len(data)
    op = data[off]
    if op not in OPS:
        return Op(off, op, off + 1, err='bad opcode %02X' % op)
    ln = OPS[op][0]
    if ln == MSG:
        e = msg_end(data, off + 1)
        if e < 0:
            return Op(off, op, n, err='unterminated message')
        return Op(off, op, e + 1, text=(off + 1, e))
    end = off + 1 + ln
    if end > n:
        return Op(off, op, n, err='truncated operands')
    tg = []
    for fld, base, kind in JUMPS.get(op, ()):
        if op == 0x3B and data[off + 1] == 0xFF:
            kind = 'ptr?'            # pointer is ignored by the game when byte0 == FF
        tg.append((kind, off + 1 + base + s16(data, off + 1 + fld)))
    return Op(off, op, end, targets=tg)


def parse(data, start=0, stop=None, stop_at_end_op=False):
    """Linear walk from start to stop (default: end of file).  Returns a list
    of Op.  Stops early on an undecodable op (Op.err set), or, with
    stop_at_end_op, after the first op that never falls through
    (ret/jmp/halt/goto-file/end-event/switch3).  In every EVENTGRP/BEVTGRP
    file a full linear walk from 0 lands exactly on the file end and
    produces the same op boundaries as the recursive-descent walk."""
    stop = len(data) if stop is None else stop
    ops = []
    i = start
    while i < stop:
        o = decode_op(data, i)
        ops.append(o)
        if o.err:
            break
        i = o.end
        if stop_at_end_op and OPS[o.op][3] == 'end':
            break
    return ops


def parse_rd(data, entries=(0,)):
    """Recursive descent from entry points, following jumps/calls/pointers.
    Returns (dict off->Op, list of problems, list of op offsets after which
    the walk fell through exactly to EOF -- not counted as a problem, seen in
    battle scripts that end with a yield op)."""
    seen = {}
    owner = {}          # byte offset -> op start (to detect overlaps)
    problems = []
    eof = []
    work = list(entries)
    n = len(data)
    while work:
        i = work.pop()
        last = None
        while True:
            if i in seen:
                break
            if i == n and last is not None:
                eof.append(last)     # fell through to EOF (e.g. after a yield op)
                break
            if not 0 <= i < n:
                problems.append('target %X out of file' % i)
                break
            if i in owner:
                problems.append('target %X lands inside op at %X' % (i, owner[i]))
                break
            o = decode_op(data, i)
            seen[i] = o
            for b in range(o.off + 1, o.end):
                if b in owner or b in seen:
                    problems.append('op %X overlaps op at %X' % (o.off, owner.get(b, b)))
                    break
                owner[b] = o.off
            if o.err:
                problems.append('%X: %s' % (i, o.err))
                break
            for kind, t in o.targets:
                work.append(t)
            if OPS[o.op][3] == 'end':
                break
            last = o.off
            i = o.end
    return seen, problems, eof


def coverage(seen):
    return sum(o.size for o in seen.values())


def gaps(data, seen):
    """Byte ranges not covered by reachable ops."""
    cov = bytearray(len(data))
    for o in seen.values():
        for b in range(o.off, min(o.end, len(data))):
            cov[b] = 1
    out = []
    i = 0
    n = len(data)
    while i < n:
        if not cov[i]:
            j = i
            while j < n and not cov[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def analyse(data):
    """Full analysis: recursive descent from 0, then linear sweep of the
    uncovered gaps (dead code / data).  Returns dict."""
    seen, problems, eof = parse_rd(data, [0])
    reach = dict(seen)
    dead = {}
    dead_err = []
    # sweep gaps linearly; anything decodable is kept as 'dead' code
    for a, b in gaps(data, seen):
        i = a
        while i < b:
            o = decode_op(data, i)
            if o.err or o.end > b:
                dead_err.append((i, o.err or 'runs into reachable code'))
                break
            dead[i] = o
            i = o.end
    allops = dict(reach)
    allops.update(dead)
    # op 70 must be followed by a fade op of exactly the size it skips
    for o in allops.values():
        if o.op == 0x70:
            nx = allops.get(o.end)
            want = 3 if data[o.off + 2] < 2 else 6 if data[o.off + 2] == 2 else 7
            if nx is None or nx.op not in (0x13, 0x14, 0x15, 0x16) or nx.size != want:
                problems.append('op 70 at %X not followed by a %d-byte fade op' % (o.off, want))
    # jump-target boundary check over everything
    bad_t = []
    for o in allops.values():
        for kind, t in o.targets:
            if t not in allops:
                bad_t.append((o.off, t))
    return dict(reach=reach, dead=dead, problems=problems,
                dead_err=dead_err, bad_targets=bad_t, ops=allops, eof=eof)


def messages(data, ops=None):
    """[(off_of_1C, text_start, text_end_incl_FA)] for every message op
    (reachable or dead code), sorted."""
    if ops is None:
        ops = analyse(data)['ops']
    out = []
    for o in sorted(ops.values(), key=lambda o: o.off):
        if o.op == 0x1C and o.text:
            out.append((o.off, o.text[0], o.text[1]))
    return out


def fmt_op(data, o, mark=''):
    name = OPS[o.op][1] if o.op in OPS else '???'
    if o.op == 0x1C and o.text:
        txt = bscodec.decode(data, o.text[0], o.text[1])
        return '%s%05X  1C  msg [%X..%X] %s' % (mark, o.off, o.text[0], o.text[1], txt)
    raw = data[o.off + 1:o.end].hex(' ')
    s = '%s%05X  %02X  %-24s %s' % (mark, o.off, o.op, raw, name)
    if o.targets:
        s += '  -> ' + ', '.join('%s %X' % (k, t) for k, t in o.targets)
    if o.err:
        s += '  !! ' + o.err
    return s


def dump(path, out=None):
    data = open(path, 'rb').read()
    r = analyse(data)
    ops = r['ops']
    tgts = {}
    for o in ops.values():
        for k, t in o.targets:
            tgts.setdefault(t, []).append((k, o.off))
    lines = ['; %s  size %X  reachable %d bytes  dead %d bytes' % (
        os.path.basename(path), len(data), coverage(r['reach']), coverage(r['dead']))]
    i = 0
    n = len(data)
    while i < n:
        if i in ops:
            o = ops[i]
            if i in tgts:
                lines.append('L%05X:   ; from %s' % (i, ', '.join('%s@%X' % x for x in tgts[i])))
            lines.append(fmt_op(data, o, ' ' if i in r['reach'] else 'd'))
            i = o.end
        else:
            j = i
            while j < n and j not in ops:
                j += 1
            for k in range(i, j, 16):
                lines.append('x%05X  db %s' % (k, data[k:min(j, k + 16)].hex(' ')))
            i = j
    for p in r['problems']:
        lines.append('; PROBLEM ' + p)
    for a, e in r['dead_err']:
        lines.append('; DEAD-SWEEP stop %X: %s' % (a, e))
    for a, t in r['bad_targets']:
        lines.append('; BAD TARGET from %X -> %X' % (a, t))
    text = '\n'.join(lines) + '\n'
    if out:
        open(out, 'w', encoding='utf-8').write(text)
    else:
        sys.stdout.buffer.write(text.encode('utf-8', 'replace'))


def check(dirs):
    """Per file: bytes reached from offset 0 (recursive descent), bytes only
    reachable by the linear sweep of unreached gaps (dead code), bytes that
    could not be decoded at all, message count, and alignment flags:
      jumps  - every jump/call/pointer target is an op boundary and the
               recursive walk found no overlapping ops
      linear - a plain linear walk from 0 decodes every op without error,
               ends exactly at EOF and agrees with the recursive-walk boundaries
      end    - how the code ends: 'term' (last op is ret/jmp/halt/end-event...)
               or 'eof+yield' (falls off the end after a yield op)
    """
    tot = dict(files=0, clean=0, msgs=0, tbytes=0, lin=0)
    for d in dirs:
        files = sorted(glob.glob(os.path.join(d, '*.EVD')))
        print('== %s (%d files)' % (os.path.basename(d), len(files)))
        for f in files:
            data = open(f, 'rb').read()
            r = analyse(data)
            msgs = messages(data, r['ops'])
            tb = sum(e - s + 1 for _, s, e in msgs)
            rc = coverage(r['reach'])
            dc = coverage(r['dead'])
            unk = len(data) - rc - dc
            ok = not r['problems'] and not r['bad_targets'] and unk == 0
            lin = parse(data)
            lin_ok = (lin and not lin[-1].err and lin[-1].end == len(data)
                      and all(o.off in r['ops'] for o in lin)
                      and len(lin) == len(r['ops']))
            end = 'eof+yield' if r['eof'] else 'term'
            tot['files'] += 1
            tot['clean'] += ok
            tot['lin'] += bool(lin_ok)
            tot['msgs'] += len(msgs)
            tot['tbytes'] += tb
            print('%-13s size %6d reach %6d dead %5d undecoded %5d msgs %4d jumps %s linear %s end %s' % (
                os.path.basename(f), len(data), rc, dc, unk, len(msgs),
                'OK' if ok else 'BAD', 'OK' if lin_ok else 'BAD', end))
            for p in r['problems'][:5]:
                print('     problem:', p)
            for a, t in r['bad_targets'][:5]:
                print('     bad target %X -> %X' % (a, t))
            for a, e in r['dead_err'][:3]:
                print('     dead sweep stopped at %X: %s' % (a, e))
    print('TOTAL files %(files)d  jumps-OK %(clean)d  linear-OK %(lin)d  '
          'messages %(msgs)d  text bytes %(tbytes)d (incl. FA)' % tot)


def main():
    a = sys.argv[1:]
    if not a or a[0] == 'check':
        check(a[1:] or [EVENTGRP, BEVTGRP])
    elif a[0] == 'dump':
        dump(a[1], a[2] if len(a) > 2 else None)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
