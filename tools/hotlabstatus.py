"""Write the labstatus.json strings into the running game's RAM (test without rebuilding).
    python tools/hotlabstatus.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labstatus
from gdbmem import Gdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
exe = open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read()
new, rep = labstatus.patch(exe)
g = Gdb()
try:
    for r in labstatus.rows():
        a = int(r['addr'], 16); o = a - 0x80010000 + 0x800
        cur = g.read(a, r['size'] + 2)
        assert cur == exe[o:o + r['size'] + 2], ('RAM differs', r['addr'])
        g.write(a, new[o:o + r['size'] + 2])
    print(rep)
finally:
    g.close()
