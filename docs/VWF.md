# VWF — Brave Saga dialogue window

`tools/vwf.py` builds the shared translated font from the 12 px proportional Fusion Pixel
Latin glyphs. `tools/fontstyle.py` draws a vertical gradient and a one-pixel down-right
shadow in the original 4bpp cells. It reserves indices 8–14 for the gradient and 15 for the
shadow. The build checks that each glyph and its shadow fit inside the original advance.
The lowest cell row retains all foreground pixels, with the shadow clipped at the cell edge.

## How the game draws a message

Renderer 0x8003D260, window 0x80197D14. Every glyph is one SPRT from a 4 x 24 grid at
0x80197D34 (x = 16 + 12*col, y = 160 + 16*line). For each glyph the 1bpp font is
rasterised into a 16x12 4bpp cell (0x80197C90) and uploaded with LoadImage into that
sprite's own texture cell (u = 16*cell, 16 px wide).

## The hook

`j vwf_dlg` at 0x8003D3B8 (the "prefix byte?" `bltz`; its delay slot `addiu t2,zero,0x100`
is harmless). For bytes 0x20..0x7E the hook packs as many English glyphs as fit into
the 16 px cell, then moves that cell's sprite to `line_x + cursor` and widens it to 16.
Other bytes (original 1-byte glyphs 0x00..0x1F / 0x7F..0xF6, 2-byte FB..FF xx) take the
original path, advancing the cursor by 12. The cursor (0x8000EBF0) resets at column 0.
Return to 0x8003D3E8. 24 cells hold far more than the 288 px line, so the script wraps
lines itself (`F9 1C`); `tools/script.py` checks every line against 276 px (+12 indent).

## Resident code

The boot stub at `0x80190000` copies the payload from `0x80190100` to
`0x8000E800..0x8000FA3F`, calls FlushCache, and resumes the original BSS clear.
Entry `0x80011C18` jumps to that stub. The shared glyph renderer at `0x8000EC60`
fits between the advance table and the gameplay UI renderer. Palette hooks at
`0x8003D674` and `0x801C38F8` populate the high entries before the native palette uploads.
The dialogue hook fills five color banks and the lab hook fills its default white bank.
In DuckStation, the dialogue and Data Load framebuffers contain all eight foreground shades
and the dark shadow. A call through the gameplay UI renderer matched the expected 4bpp pixels.

## Real hardware notes

- Kernel RAM 0x8000E800..0x8000FA40 (dialogue hook, font, UI string routine, lab printer hook + buffers) is assumed free: observed zero at runtime in
  DuckStation (with the real BIOS image `ps-22a.bin`); other BIOS revisions are untested.
- The hook uses only native SPRT primitives and LoadImage; no emulator extensions.
- Packing 2-3 letters per cell makes English print up to 3x faster per frame than
  Japanese (one cell per frame) — cosmetic.

## UI strings (0.3.0)

`0x8003DAA4 draw_str(dst, str, count)` — the fixed-length string drawer used for unit and
weapon names (21 callers; per SJIS halfword it called the glyph drawer 0x8003D970 and moved
12 px in a 4bpp buffer with 128-byte rows). It is replaced by `ui_str` (resident at
0x8000F100, `j` at 0x8003DAA4): ASCII bytes use the Latin font at a pixel cursor, SJIS pairs
use the original glyph drawer at the next even pixel, stop at NUL or at count*12 px.
Verified on the emulated CPU with `tools/ui_probe.py` (mixed ASCII/Japanese string, limit
respected). Name tables are patched by `tools/exetext.py` (ASCII, NUL-padded 22-byte fields).

When `count > 0` and the string starts with ASCII, `ui_str` clears the field before drawing
to remove pixels from earlier values. The helper replaces the foreground nibble and writes
shadows only into transparent pixels. Japanese strings continue through the original drawer.

## Lab printer (0.5.0)

`0x801C3E70 printer(fmt, x, y, count, ...)` draws all `LABO.BIN/LABOTXT.TXT` text (tutorial
and lab screens; see docs/MENUS.md). It reads 2-byte units, looks each code up in FONTTBL and
LoadImages a 16x16 4bpp cell (ink = 1, glyph rows 0..11 like FONT12) into the text canvas at
VRAM (`*0x801C7698` + x/4, `*0x801C769A` + y), 12 px per glyph (digits 8 px). With
`count > 0` it is a typewriter (a few units per call; unit index in the byte 0x801C71BF, pen
in 0x801C71C0/2).

**Encoding: ASCII pairs.** Everything in that system counts halfwords (the loader's CRLF
scan, the typewriter index, the `%s` cursor 0x801C71BD), so instead of teaching it single
bytes, English is stored as pairs: a unit whose first byte is 0x20..0x7F holds two English
letters. Odd runs are padded with 0x7F (zero width, not drawn); `%s %d %D %p` and the `￥`
break (81 8F) stay 2-byte units at even offsets (the printer only tests for `%` there). Every
line therefore keeps an even length and the loader is unchanged. `tools/menutext.py` does
the encoding. Typewriter text now appears two letters per step.

**Hook** `j lab_vwf` at 0x801C4A70 (the `＊` test, reached for every code except `￥`;
the two replaced instructions are re-run on the Japanese path). Resident at 0x8000F400:

- English pair: the 8 px digit catch-up (flags 0x801C71BB) is applied as in the original;
  then DrawSync(0) (the single compose buffer may still be queued from the last upload),
  compose both letters from the Latin font (`FONT`/`WIDTHS`) in `LAB_BUF` (0x8000F940)
  starting at x0 = x & ~3, and upload just the needed 4 px columns x 16 rows through the
  game's own LoadImage wrapper 0x80019D1C. The pixels left of x in the first column come
  from `LAB_CARRY` (0x8000F910, last column of the previous English upload) when the pen is
  exactly where that upload ended (`LAB_KEY` 0x8000F900 = x | y << 16); otherwise they are
  cleared, as the original 16 px cells did. Pen (local x, and the typewriter pen) advances
  by the proportional widths; continue at the loop step 0x801C4F1C.
- Other codes: if the pen is where English text just ended and not on a 4 px boundary, it
  moves to the next boundary (so the 16 px JP cell does not cut the last letter); then back
  to 0x801C4A78. Pure Japanese text is drawn exactly as before.

Verified in DuckStation: tutorial list, sub-list, a 9-line help page (typewriter), and a
test line mixing English, katakana, ASCII digits and full-width digits (`v050_mixed.png`).

Notes / risks:
- One DrawSync per English pair. If a printer call happens while the GPU is drawing a frame,
  the first pair waits for that frame to finish; with lab-sized text this was not visible.
  Real hardware behaves the same (DrawSync/LoadImage are libgpu calls, no emulator tricks).
- `%s` arguments that are ASCII (e.g. the EXE's NUL-padded 22-byte name fields) are read as
  pairs too. The printer ends an argument when the NEXT unit starts with NUL; for a 21-char
  name (two weapon names) the last pair is `x NUL` and the next unit is already the next
  field, so the hook ends the argument itself after a pair whose second byte is NUL
  (same bookkeeping as the printer at 0x801C4774). Not seen in game yet (lab only).
- Lines 660..914 (resist/weak) are copied with a fixed 22-byte memcpy (0x801AF9E4) before
  printing: the builder keeps them <= 20 bytes so the NUL NUL is copied too.

## Menu strings (other renderers)

(Pre-0.4 note; the tutorial/lab text turned out to use the lab printer above.) Some menus do NOT use draw_str: their SJIS text is converted to
FONT12 glyph indices by a compiled switch at ~0x801CFxxx (cases per SJIS code, default
0x801DA420 = glyph 0x27 '？'), then drawn in fixed 12 px cells. ASCII written there shows
as '?'. Options: hook the converter entry to map ASCII (e.g. to the font's full-width
capitals at glyph 0x0B..0x24 / bold caps 0x100..0x119 — monospaced caps), or give that
renderer its own VWF. Menu strings live in loaded data (e.g. tutorial list at 0x8013F600)
and in the EXE (see work/source/scan/exe_sjis_high.txt).
