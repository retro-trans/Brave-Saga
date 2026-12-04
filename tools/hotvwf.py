"""Hot-load the VWF payload + hooks into the running game (debug aid).
    python tools/hotvwf.py            write payload to 0x8000E800 and the hook words
Writes at the pad breakpoint (VSync). Reload the screen's palette, or boot the
patched disc, to preview the shaded glyphs."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battleskip
import vwf
import fontstyle
from gdbdbg import Dbg

def main():
    payload, labels = vwf.build_payload()
    d = Dbg()
    try:
        d.wait(1)
        d.g.write(vwf.KBASE, payload)
        d.g.write(vwf.FONT, vwf.font_image())
        d.g.write(vwf.DLG_HOOK, struct.pack('<I', vwf.j(labels['vwf_dlg'])))
        d.g.write(vwf.UI_HOOK, struct.pack('<II', vwf.j(labels['ui_str']), 0))
        d.g.write(vwf.LAB_HOOK, struct.pack('<II', vwf.j(labels['lab_vwf']), 0))
        for hooks in (fontstyle.hook_words(labels), battleskip.hook_words(labels)):
            for address, (_, word) in hooks.items():
                d.g.write(address, struct.pack('<I', word))
        print('payload %d bytes at %08X, hook %08X' % (len(payload), vwf.KBASE, vwf.DLG_HOOK))
    finally:
        d.close()

if __name__ == '__main__':
    main()
