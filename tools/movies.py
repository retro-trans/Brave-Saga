"""Render and insert transparent English subtitles into Brave Saga's STR movies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import struct
import subprocess

from PIL import Image, ImageDraw, ImageFont

from build_disc import Disc, SECTOR


ROOT = Path(__file__).resolve().parent.parent
RETAIL = ROOT / 'Shin Sedai Robot Senki - Brave Saga (Japan).bin'
WORK = ROOT / 'work' / 'build' / 'movies'
TRANSLATIONS = ROOT / 'work' / 'translation' / 'en' / 'movies.en.json'
SOURCE = ROOT / 'tools' / 'MovieOverlay.java'
WIDTH, HEIGHT = 320, 240
FPS = 15
SCALE = 4
MAX_WIDTH = 284
FONT_PATH = Path(os.environ.get('BRAVE_SUBTITLE_FONT',
                               Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'arialbd.ttf'))


def patch_player(exe):
    """Allow a fresh Start press on the first and every later viewing."""
    address = 0x80010F44
    offset = address - 0x80010000 + 0x800
    original = struct.pack('<8I', 0x3C098005, 0x952965EC, 0x910A0007, 0x31290008,
                           0x11200004, 0x314A0001, 0x11400002, 0x240A0002)
    if exe[offset:offset + len(original)] != original:
        raise ValueError('Unexpected movie-controller code at 0x%08X' % address)

    # Use player 1's newly pressed bits at 0x800565F0. Keep the MIPS load delay
    # and let Start reach the original stop-flag store without the watched test.
    replacement = struct.pack('<8I', 0x3C098005, 0x952965F0, 0, 0x31290008,
                              0x11200004, 0, 0, 0x240A0002)
    return exe[:offset] + replacement + exe[offset + len(original):], {
        'address': '%08X' % address,
        'button': 'Start',
        'old_words': original.hex(),
        'new_words': replacement.hex(),
    }


def checked_run(args):
    result = subprocess.run([str(arg) for arg in args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout.strip()


def compile_encoder():
    lib = os.environ.get('JPSXDEC_JAR')
    jar = Path(lib).resolve() if lib else next((WORK / 'vendor').rglob('jpsxdec.jar'), None)
    if not jar or not jar.is_file():
        raise FileNotFoundError('Set JPSXDEC_JAR to the jPSXdec 2.1 beta jar. See docs/MOVIES.md.')
    classes = WORK / 'classes'
    classes.mkdir(parents=True, exist_ok=True)
    checked_run(['javac', '--release', '8', '-cp', jar, '-d', classes, SOURCE])
    return os.pathsep.join(map(str, (classes, jar)))


@lru_cache(maxsize=None)
def subtitle_font():
    return ImageFont.truetype(str(FONT_PATH), 16 * SCALE)


def width(text):
    return subtitle_font().getlength(text) / SCALE


def lines_for(text):
    if '\n' in text:
        lines = text.split('\n')
    elif width(text) <= MAX_WIDTH:
        lines = [text]
    else:
        words = text.split()
        splits = [(' '.join(words[:i]), ' '.join(words[i:])) for i in range(1, len(words))]
        if not splits:
            raise ValueError('Subtitle has an oversized word: ' + text)
        # Give the eye a reasonably balanced pair of lines, keeping the original wording.
        lines = min(splits, key=lambda pair: max(map(width, pair)))
    if not 1 <= len(lines) <= 2 or any(not line or width(line) > MAX_WIDTH for line in lines):
        raise ValueError('Subtitle exceeds two lines at 320 px: ' + text)
    return lines


def render(cues, image_path):
    img = Image.new('RGBA', (WIDTH * SCALE, HEIGHT * SCALE))
    draw = ImageDraw.Draw(img)
    occupied = set()
    for kind, position, text in cues:
        if position in occupied:
            raise ValueError('Two simultaneous subtitles at ' + position)
        occupied.add(position)
        if kind == 'lyric':
            text = '♪ ' + text + ' ♪'
        lines = lines_for(text)
        baseline = 33 if position == 'top' else 219 - 18 * (len(lines) - 1)
        for line in lines:
            draw.text((WIDTH * SCALE // 2, baseline * SCALE), line, anchor='ms',
                      font=subtitle_font(), fill='white', stroke_width=round(1.6 * SCALE),
                      stroke_fill=(8, 8, 8, 255))
            baseline += 18
    img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).save(image_path)


def raw_movie(disc, entry):
    disc.f.seek(entry.lba * SECTOR)
    return disc.f.read(((entry.size + 2047) // 2048) * SECTOR)


def clock(raw):
    video = []
    first_audio = None
    for offset in range(0, len(raw), SECTOR):
        if raw[offset + 18] & 4 and first_audio is None:
            first_audio = offset // SECTOR
        if raw[offset + 24:offset + 30] == b'\x60\x01\x01\x80\x00\x00':
            _, frame = struct.unpack_from('<HI', raw, offset + 30)
            video.append(frame)
    if not video or video != list(range(1, len(video) + 1)) or first_audio is None:
        raise ValueError('Unexpected movie timing or incomplete source')
    return len(video), first_audio


def plan_clip(data, frames, folder):
    active = [[] for _ in range(frames)]
    for cue in data['cues']:
        start, end = cue['start'], cue['end']
        text = cue['en']
        kind = cue.get('kind', 'dialogue')
        position = cue.get('position', 'bottom')
        if kind not in ('dialogue', 'lyric', 'sign') or position not in ('top', 'bottom'):
            raise ValueError('Unexpected subtitle style: ' + str(cue))
        if not text or text != text.strip() or not 0 <= start < end <= frames / FPS:
            raise ValueError('Invalid subtitle cue: ' + str(cue))
        first = math.ceil(start * FPS - 1e-6)
        last = math.ceil(end * FPS - 1e-6)
        if last <= first:
            raise ValueError('Subtitle spans zero frames: ' + str(cue))
        for frame in range(first, last):
            active[frame].append((kind, position, text))

    plans = []
    overlays = {}
    i = 0
    while i < frames:
        j = i + 1
        while j < frames and active[i] == active[j]:
            j += 1
        if active[i]:
            key = tuple(active[i])
            if key not in overlays:
                name = 'overlay-%03d.png' % len(overlays)
                render(key, folder / name)
                overlays[key] = name
            plans.append('%d\t%d\t%s\n' % (i + 1, j, overlays[key]))
        i = j
    plan = folder / 'plan.tsv'
    plan.write_text(''.join(plans), encoding='utf-8')
    return plan


def encode_clip(name, data, source_path, entry, classpath):
    folder = WORK / 'rendered' / name
    folder.mkdir(parents=True, exist_ok=True)
    with open(source_path, 'rb') as stream:
        stream.seek(entry.lba * SECTOR)
        raw = stream.read(((entry.size + 2047) // 2048) * SECTOR)
    frames, start_audio = clock(raw)
    report = {'video_frames': frames, 'first_xa_sector': start_audio, 'cues': len(data['cues'])}
    if not data['cues']:
        if not data.get('note'):
            raise ValueError(name + ' needs a reason for having no cues')
        return None, report
    plan = plan_clip(data, frames, folder)
    source, output = folder / 'retail.mov', folder / 'english.mov'
    source.write_bytes(raw)
    result = checked_run(['java', '-Xmx512m', '-Djava.awt.headless=true', '-cp', classpath,
                          'MovieOverlay', source, plan, output])
    decoded, modified, recompressed = map(int, result.split())
    if decoded != frames or not modified:
        raise ValueError('Encoder did not process the expected frames')
    report.update({'edited_frames': modified, 'fully_reencoded_frames': recompressed})
    return output, report


def manifest():
    return json.loads(TRANSLATIONS.read_text(encoding='utf-8'))


def patch(disc, payloads):
    report = {}
    for name, (output, stats) in payloads.items():
        report[name] = stats
        if output:
            stats['rewritten_sectors'] = disc.write_raw_sectors(name + '.MOV', output.read_bytes())
    return report


def stage(source_path, data, selected=None):
    classpath = compile_encoder()
    source = Disc(source_path, 'rb')
    try:
        entries = {e.path[:-4]: e for e in source.entries.values() if e.path.endswith('.MOV')}
        if selected is None and set(data) != set(entries):
            raise ValueError('Movie manifest does not match disc: ' + str(sorted(set(data) ^ set(entries))))
        pending = sorted(entries if selected is None else selected)
        payloads = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            tasks = {name: pool.submit(encode_clip, name, data[name], source_path, entries[name], classpath)
                     for name in pending}
            for name, task in tasks.items():
                try:
                    payloads[name] = task.result()
                except Exception as exc:
                    raise RuntimeError('Could not subtitle ' + name) from exc
                print(name, payloads[name][1], flush=True)
        return payloads
    finally:
        source.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clip', nargs='*', help='Optional movie IDs, such as VBS69')
    parser.add_argument('--manifest', type=Path, default=TRANSLATIONS, help='Cue JSON to use for preview')
    args = parser.parse_args()
    stage(RETAIL, json.loads(args.manifest.read_text(encoding='utf-8')), args.clip or None)
