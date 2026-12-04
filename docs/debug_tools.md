# In-game debug tools (DuckStation + GDB) — Brave Saga (SLPS-01756)

Method: `debug_tools_guide.md`. All tools talk to the project's portable DuckStation
(`work/emulator/duckstation`, audio muted, `[Debug] GDBServerPort = 2361`, env
`BS_GDB_PORT`). `tools/emu.ps1` starts / stops only this copy (matched by its full path).

| Tool | What it does |
| --- | --- |
| `tools/emu.ps1 start <cue>` / `stop` | start / stop the project emulator (one instance; the built image is locked while it runs) |
| `tools/gdbdbg.py run "press circle 4; wait 60; shot x.png"` | virtual pad + framebuffer grabs, no window focus needed. `shot` writes both buffers (`x.png` = y 0, `x_b.png` = y 240), `vram x.png`, `until <addr> [frames]`, `dump` |
| `tools/gdbpresshits.py <button> <frames> <addr>...` | press a button, count breakpoint hits over N frames |
| `tools/gdbhits.py <stops> <addr>...` | count breakpoint hits (+ ra/a0/a1/v0 of the first) |
| `tools/gdbwatch.py <addr> [hits] [len]` | write watchpoint log (pc, ra, value, a0-a3) |
| `tools/gdbrects.py <frames> [out]` | log LoadImage / MoveImage / StoreImage rects |
| `tools/gdbmem.py read/dumpram/regs` | memory access (`dumpram` = 2 MiB) |
| `tools/gdbreset.py` | clear stale breakpoints and resume |
| `tools/lvprobe.py <outdir>` | run the EXP / level-up window code on the emulated CPU with a forced level-up record and render its text buffers (in a battle; docs/MENUS.md section 5) |
| `tools/hotvwf.py` | write the current VWF payload + dialogue hook into the running game |
| `tools/fasttrace.py <s> <out> [every] [shot_s]` | story tracer without per-frame stops: logs LoadImage >= 1024 halfwords (source, caller), presses circle on messages, screenshot every shot_s seconds (GDB interrupt) when no message is shown |
| `tools/playto.py <addr> <out> [n] [step]` | advance the story (circle on messages) until the game executes addr, then n screenshots step frames apart (e.g. 8003A7E4 = battle start card) |
| `tools/cardprobe.py <n> <out.png>` | run the battle-card loader 0x8003A7E4(n) on the emulated CPU and render the VRAM result (SSM.GRP from the running disc) |
| `tools/hotlabstatus.py` | write the labstatus.json strings (unit list / status labels) into the running game |
| `tools/bslz.py d/c <in> <out>` | the game's LZ codec (0x80014BAC): map backgrounds, SSM cards |

## Addresses

| addr | meaning |
| --- | --- |
| 0x80011C18 | EXE entry; 0x80011C18..0x80011C30 clears BSS 0x8004C3A0..0x8019E0D3 (all zero in the file) |
| 0x800113E4 | VSync pad processing (pad buffers 0x800565A4 / 0x800565C8, held word +0x48, pressed +0x4C). **Input hook 0x8001146C: t1 = held bits** (pad 1 low 16, raw PS order: Select 0x1, Start 0x8, Up 0x10, Right 0x20, Down 0x40, Left 0x80, L2 0x100, R2 0x200, L1 0x400, R1 0x800, Tri 0x1000, Circle 0x2000, Cross 0x4000, Square 0x8000). Runs once per frame. |
| 0x8001A5E4 / 0x8001A644 / 0x8001A6A4 | LoadImage / StoreImage / MoveImage |
| 0x8001A338 | DrawSync |
| 0x8001568C | BIOS A(44h) FlushCache stub |
| 0x8001024C | load file by path (archive lookup) into a malloc'd buffer |
| 0x80011C94 | malloc (top-down; heap 0x80056E54..0x80186E54, current top at 0x80056E4C) |
| 0x8003ABC8 | load event file (EVENTGRP.BIN\EVENTnnn.EVD) -> ctx+0 |
| 0x8003AD70 | event interpreter dispatch, jump table 0x8003ADA8 (124 ops), context 0x80197A94 (+0x0C PC). See `docs/evd_format.md` |
| 0x8003B688 | op 0x1C message: re-runs each frame until the window reports done |
| 0x8003D260 | message renderer, window struct 0x80197D14 (+0 state, +2 max lines, +8 line, +9 col, +0xA speed, +0x1C text ptr), sprites 0x80197D34 (96 x SPRT, 4 lines x 24 cols), cell buffer 0x80197C90 (16x12 4bpp) |
| 0x8003D908 | rasterise 12x12 glyph a0 into a 4bpp cell (font in RAM at *0x80197D10) |
| 0x8003D8BC | SJIS -> glyph lookup in the table at 0x80046AF0 (used by menu/UI text) |
| 0x8003D970 | draw one SJIS glyph into a 4bpp buffer (UI text) |
| 0x80046AF0 | glyph order table (1415 SJIS codes, index = FONT12 glyph) |

## Scratch / resident memory

| range | use |
| --- | --- |
| 0x8000D000-0x8000DC20 | gdbdbg screenshot scratch (zero at runtime, observed) |
| 0x8000E800–0x8000FFFF | VWF, lab printer buffers, and battle skip prompt (resident block copied at boot) |
| 0x8000DF80-0x8000E4F8 | non-zero at runtime (BIOS); do not touch |

## Notes

- **Execution breakpoints only fire reliably at basic-block starts** in this DuckStation
  build (a breakpoint at 0x8003D388, mid-block, never fired while the code ran).
  Use function entries / branch targets, or a write watchpoint (`Z2`), which always works.
  Read watchpoints (`Z3`) are accepted.
- The display is 320x240, double-buffered at VRAM y=0 and y=240.
- The title draws `TITLE.BIN/BS_L.TIM` 30 px below its source rows in the 320×240
  framebuffer. The GitHub credit and version occupy rows 173–184 and 185–193, aligned
  at x=255 beneath SAGA in the 12px proportional Fusion Pixel font. The flashing Start
  prompt begins at row 195.
  See `tools/title_credit.py`.
- The title times out into an attract demo after ~30 s.
- DuckStation 0.1-12070 previously crashed while input was injected after the prologue. For the
  v0.10.1 skip check, inject Start at the pad hook when the caller returns to `0x80010F24`.
  The native player then reaches cleanup at `0x80010C54`. This worked with VBS61 and VBS22.

## Hot reload

`tools/hotvwf.py` writes the VWF payload, text hooks, and palette hooks at the pad breakpoint.
Enter a scene that reloads the font palette to see the shaded lettering, or boot the patched
disc. Script changes need a rebuilt disc (the event file is reloaded from
disc when the event starts); a message already on screen can be overwritten in RAM
for quick tests (same length only — never write past its `FA`).

## Savestates

None kept yet (`work/emulator/states/`).

## Not done yet (from the guide)

Savestate reader, thread-aware safe halt, scene preview (inject a message block
into the interpreter), coverage scan of the built image.
