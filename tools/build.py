"""Build the English disc image.

    python tools/build.py <version>        e.g. 0.1.0
    python tools/build.py <version> --dialogue-only  uses an extracted disc and local event edits

Output: work/output/Brave Saga (English v<version>).bin/.cue
Steps:
  1. SLPS_017.56  <- VWF boot stub, resident payload, dialogue + UI string + lab printer hooks (tools/vwf.py),
                     English unit / weapon names (tools/exetext.py), terrain info box (tools/terrain.py),
                     attack/item panel captions (tools/glyphlabels.py),
                     EXP / level-up windows (tools/levelup.py),
                     lab-printer EXE strings (tools/labexe.py), unit status / list labels (tools/labstatus.py),
                     Start-button battle animation skip in the resident payload (tools/battleskip.py),
                     memory-card progress line (tools/save_menu.py),
                     opening captions (tools/opening.py)
  2. EVENTGRP.BIN <- event scripts rebuilt from work/translation/en/events (tools/script.py)
  4. SYSDATA.BIN <- English battle command plates (tools/plates.py), caption glyphs in FONT12.GRP (tools/glyphlabels.py),
                    victory-condition cards in SSM.GRP (tools/victorycards.py)
  5. LABO.BIN    <- lab/tutorial text from labotxt.json, English as ASCII pairs (tools/menutext.py)
  3. TITLE.BIN    <- title credit (tools/title_credit.py) and opening wordmarks (tools/opening.py)
  6. EMAP.BIN     <- English chapter title cards EMAP101..180 (tools/titlecards.py)
  7. VBS*.MOV    <- English FMV subtitles and a Start-button movie skip in the EXE (tools/movies.py)
Writes work/output/build_<version>.json (patch records, fit report, file sizes).
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exetext       # noqa: E402
import glyphlabels   # noqa: E402
import labexe       # noqa: E402
import labstatus    # noqa: E402
import levelup      # noqa: E402
import grp           # noqa: E402
import menutext      # noqa: E402
import movies        # noqa: E402
import opening       # noqa: E402
import plates        # noqa: E402
import save_menu     # noqa: E402
import script        # noqa: E402
import terrain       # noqa: E402
import title_credit  # noqa: E402
import titlecards    # noqa: E402
import victorycards  # noqa: E402
import vwf           # noqa: E402
from build_disc import Disc  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_BIN = os.path.join(ROOT, 'Shin Sedai Robot Senki - Brave Saga (Japan).bin')
DISC = os.path.join(ROOT, 'work', 'source', 'disc')
GRP = os.path.join(ROOT, 'work', 'source', 'grp')
BUILD = os.path.join(ROOT, 'work', 'build')
OUT = os.path.join(ROOT, 'work', 'output')


def stage_group(name, replacements):
    """Copy work/source/grp/<name> to work/build/grp/<name>, overwrite files, return archive bytes."""
    src = os.path.join(GRP, name)
    dst = os.path.join(BUILD, 'grp', name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    for fn, data in replacements.items():
        assert os.path.exists(os.path.join(dst, fn)), fn
        open(os.path.join(dst, fn), 'wb').write(data)
    out = os.path.join(BUILD, name + '.BIN')
    grp.build(dst, out)
    return open(out, 'rb').read()


def patch_full_exe(exe, log):
    exe, log['exe_text'] = exetext.patch(exe)
    exe, rep = terrain.patch(exe)
    log['exe_text'] += rep
    exe, rep = glyphlabels.patch_exe(exe)
    log['exe_text'] += rep
    exe, rep = levelup.patch(exe)
    log['exe_text'] += rep
    exe, rep = labexe.patch(exe)
    log['exe_text'] += rep
    exe, rep = labstatus.patch(exe)
    log['exe_text'] += rep
    exe, rep = save_menu.patch(exe)
    log['exe_text'] += rep
    exe, log['movie_skip'] = movies.patch_player(exe)
    exe, log['opening'] = opening.patch_exe(exe)
    return exe


def main(version, *, dialogue_only=False):
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    log = {'version': version}

    exe, rec = vwf.patch_exe(open(os.path.join(DISC, 'SLPS_017.56'), 'rb').read())
    log['exe_patches'] = [('%08X' % a, n, w) for a, n, w in rec]
    if not dialogue_only:
        exe = patch_full_exe(exe, log)
    open(os.path.join(BUILD, 'SLPS_017.56'), 'wb').write(exe)

    evdir = os.path.join(BUILD, 'events')
    report = script.build(evdir)
    log['fit_problems'] = report
    evts = {fn: open(os.path.join(evdir, fn), 'rb').read() for fn in os.listdir(evdir)}
    orig = {fn: os.path.getsize(os.path.join(GRP, 'EVENTGRP', fn)) for fn in evts}
    changed = {fn: d for fn, d in evts.items() if d != open(os.path.join(GRP, 'EVENTGRP', fn), 'rb').read()}
    log['events_changed'] = {fn: [orig[fn], len(d)] for fn, d in sorted(changed.items())}
    eventgrp = stage_group('EVENTGRP', changed)

    tdir = os.path.join(BUILD, 'title')
    log['title_credit'] = title_credit.make(version, tdir)
    title_assets = {} if dialogue_only else opening.patch_logos(os.path.join(GRP, 'TITLE'))
    title_assets.update({fn: open(os.path.join(tdir, fn), 'rb').read() for fn in ('BS_L.TIM', 'BS_R.TIM')})
    title = stage_group('TITLE', title_assets)
    files = {'SLPS_017.56': exe, 'EVENTGRP.BIN': eventgrp, 'TITLE.BIN': title}
    if dialogue_only:
        log['profile'] = 'dialogue-only'
        write_image(version, files, log)
        return

    write_full_image(version, files, log)


def write_full_image(version, files, log):
    pt = os.path.join(BUILD, 'WINDOW_7.TIM')
    plates.make(pt)
    font12 = glyphlabels.patch_font(open(os.path.join(GRP, 'SYSDATA', 'FONT12.GRP'), 'rb').read())
    ssm, log['victory_cards'] = victorycards.patch()
    sysdata = stage_group('SYSDATA', {'WINDOW_7.TIM': open(pt, 'rb').read(), 'FONT12.GRP': font12, 'SSM.GRP': ssm})
    labotxt = menutext.patch_labotxt(open(os.path.join(GRP, 'LABO', 'LABOTXT.TXT'), 'rb').read())
    labo = stage_group('LABO', {'LABOTXT.TXT': labotxt})
    cards, rep = titlecards.patch_all()
    log['title_cards'] = rep
    emap = stage_group('EMAP', cards)
    log['menus'] = ['SYSDATA/WINDOW_7.TIM command plates', 'SYSDATA/FONT12.GRP panel caption glyphs 243..255', 'LABO/LABOTXT.TXT lab + tutorial text (ASCII pairs, lab printer VWF)']
    movie_payloads = movies.stage(SRC_BIN, movies.manifest())
    files.update({'SYSDATA.BIN': sysdata, 'LABO.BIN': labo, 'EMAP.BIN': emap})
    write_image(version, files, log, movie_payloads=movie_payloads)


def write_image(version, files, log, *, movie_payloads=None):
    base = 'Brave Saga (English v%s)' % version
    out_bin = os.path.join(OUT, base + '.bin')
    d = Disc.open_copy(SRC_BIN, out_bin)
    try:
        for name, data in files.items():
            d.replace(name, data)
        if movie_payloads is not None:
            log['movies'] = movies.patch(d, movie_payloads)
    finally:
        d.close()
    with open(os.path.join(OUT, base + '.cue'), 'w', newline='\r\n') as fh:
        fh.write('FILE "%s.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n' % base)
    size_keys = ('EVENTGRP.BIN', 'TITLE.BIN', 'EMAP.BIN')
    log['sizes'] = {name: len(files[name]) for name in size_keys if name in files}
    log['sizes']['bin'] = os.path.getsize(out_bin)
    json.dump(log, open(os.path.join(OUT, 'build_%s.json' % version), 'w'), indent=1)
    print('built', out_bin)
    print('%d event files changed, %d fit problems'
          % (len(log['events_changed']), len(log['fit_problems'])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build a Brave Saga test disc')
    parser.add_argument('version', help='version displayed on the title screen')
    parser.add_argument('--dialogue-only', action='store_true',
                        help='build using locally edited event text and the shared text renderer')
    args = parser.parse_args()
    main(args.version, dialogue_only=args.dialogue_only)
