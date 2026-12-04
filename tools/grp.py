"""Brave Saga archive (.BIN group file) reader/writer.

Layout (little endian):
  u32 header_size   (bytes of header incl. name table; data starts at 0x800 boundary)
  u32 count
  count * { u16 name_off, u16 link, u32 size, u32 offset }   # 12 bytes
  ... name table: NUL-terminated 8.3 names at name_off
Files are stored at 0x800-aligned offsets.

The 'link' field is kept as-is when rebuilding (meaning unknown; looks like a
hash/chain value, not a file position).

Usage:
  python tools/grp.py list  <archive>
  python tools/grp.py x     <archive> <outdir>       # writes _index.json too
  python tools/grp.py build <indir>   <archive_out>  # uses <indir>/_index.json
"""
import json
import os
import struct
import sys


def read(path):
    d = open(path, 'rb').read()
    hs, n = struct.unpack_from('<II', d, 0)
    ents = []
    for i in range(n):
        no, link, sz, off = struct.unpack_from('<HHII', d, 8 + i * 12)
        e = d.index(b'\0', no)
        ents.append({'name': d[no:e].decode('ascii'), 'name_off': no, 'link': link,
                     'size': sz, 'offset': off})
    return d, hs, ents


def extract(path, out):
    d, hs, ents = read(path)
    os.makedirs(out, exist_ok=True)
    for e in ents:
        open(os.path.join(out, e['name']), 'wb').write(d[e['offset']:e['offset'] + e['size']])
    first = min(e['offset'] for e in ents) if ents else hs
    json.dump({'header': d[:first].hex(), 'header_size': hs, 'entries': ents},
              open(os.path.join(out, '_index.json'), 'w'), indent=1)
    return ents


def build(indir, outpath, align=0x800):
    idx = json.load(open(os.path.join(indir, '_index.json')))
    hdr = bytearray(bytes.fromhex(idx['header']))
    pos = (len(hdr) + align - 1) // align * align
    first = idx['entries'][0]['offset'] if idx['entries'] else pos
    pos = max(pos, first)  # keep original data start
    body = bytearray()
    base = pos
    for i, e in enumerate(idx['entries']):
        blob = open(os.path.join(indir, e['name']), 'rb').read()
        struct.pack_into('<HHII', hdr, 8 + i * 12, e['name_off'], e['link'], len(blob), pos)
        body += b'\0' * (pos - base - len(body))
        body += blob
        pos = (pos + len(blob) + align - 1) // align * align
    body += b'\0' * (pos - base - len(body))
    out = bytes(hdr) + b'\0' * (base - len(hdr)) + bytes(body)
    open(outpath, 'wb').write(out)
    return len(out)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'list':
        _, hs, ents = read(sys.argv[2])
        for e in ents:
            print('%-14s %08X %8d link=%04X' % (e['name'], e['offset'], e['size'], e['link']))
    elif cmd == 'x':
        print(len(extract(sys.argv[2], sys.argv[3])), 'files')
    elif cmd == 'build':
        print(build(sys.argv[2], sys.argv[3]), 'bytes')
