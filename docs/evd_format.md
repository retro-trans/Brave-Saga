# EVD event-script format (Brave Saga, SLPS-01756)

Parser and validator: `tools/evd.py` (`python tools/evd.py check`, `python tools/evd.py dump <file> <out.txt>`).

## Files

| Group | Files | Notes |
|---|---|---|
| `EVENTGRP/EVENTnnn.EVD` | 91 (000-052, 101-138) | Field and story events. All of the dialogue is here. |
| `BEVTGRP/BCHARnnn.EVD`, `BEFFECT.EVD` | 160 | Battle animation scripts. They use the same interpreter and the same op table, mostly ops 0x64-0x7B. They contain no 0x1C message ops. |

## Header and entry points

There is no header. A file is pure bytecode, and execution starts at offset 0. Op 0x10 (`goto event file`) loads the file through 0x8003ABC8 and sets PC to the start of the buffer.

The interpreter also enters code at these other points. Each one is a signed 16-bit relative pointer inside an op, and `evd.py` follows all of them:

- **0x3B / 0x3E**: actor talk or interaction script. The game stores it at actor+0x14 (table 0x80199ECC, stride 0x50). The script is run by 0x8003AD3C → 0x8003AD70 from 0x800140F8.
- **0x58 / 0x61 / 0x62 / 0x63**: resume PC, stored at ctx+8. Op 0x3D and the routine at 0x8003AC5C copy it to ctx+4, which is the main PC.
- **0x64 / 0x65 / 0x66**: battle-script callbacks, run via 0x8003AD3C from 0x80048xxx.

Every file is code from start to end. The only exceptions are a few dead bytes:

- `EVENT000` is `10 33` (goto EVENT051). It is followed by 520 bytes of unreachable debug or sample code, including one sample message.
- `EVENT043` has 2 dead bytes at the end.
- `EVENT107` has 1 dead byte.

The dead bytes still decode as valid ops. A plain linear walk from offset 0 ends exactly at EOF in all 251 files, and it gives the same op boundaries as the recursive-descent walk.

## Interpreter

- Dispatch loop: 0x8003AD70. It loads PC from ctx+0x0C, reads the op byte, stores PC+1 back, then jumps through the table at 0x8003ADA8 (124 entries, ops 0x00-0x7B). The context struct is at 0x80197A94.
- Ending a handler:
  - `j 0x8003AD70` continues with the next op.
  - `jr $ra` yields for this frame.
  - A handler that stores `PC-1` before `jr ra` re-runs the same op next frame. These are the wait ops.
  - A handler that does not store PC leaves PC at op+1, so the op has 0 operand bytes from the parser's point of view.
- Ops that never fall through:
  - 00: return. With an empty call stack it halts.
  - 01: jump.
  - 05: halt.
  - 10: goto file.
  - 38, 56: end event. They set mode byte 0x801995D5 to 8.
  - 54: 3-way switch.
- Battle scripts may end with a yield op and fall off EOF. The game kills them first, so the parser accepts this.

## Relative offsets

Every jump or pointer is a signed 16-bit little-endian value, read unaligned with lwr/lwl. The target is:

`op_offset + 1 + base + s16`

`base` is the position just past that offset field within the operands, as listed in the `JUMPS` table in `evd.py`. For op 0x54, each of the three offsets is relative to the end of its own field.

When a translation changes the length of a message, every jump or pointer that spans the changed message must be re-encoded. `decode_op()` returns all of them, as `Op.targets` plus the `JUMPS` field positions.

## Messages (op 0x1C)

The layout is `1C <text...> FA`. The text renderer is at 0x8003D260. While a message is shown, the PC stays on the 0x1C op. When the player presses a button after the FA, PC is set to the byte after FA.

Text bytes:

| Bytes | Meaning |
|---|---|
| `FB`-`FF xx` | 2-byte glyph. An FA in the second byte is not a terminator. |
| `F9 xx` | Newline. The renderer skips `xx`, which is always `1C` in the data. |
| `F8` | Wait for a key. |
| `F7` | Delay. |
| `F0`-`F6` and everything below `F0` | 1-byte glyphs. `F0`, `F1` and `F2` do occur inside text. |

A typical message is `<speaker name> F9 1C <line> F9 1C <line> ... FA`. The speaker name is part of the text.

The op right after the FA is usually 0x20 (6423 times), 0x1B (1081) or 0x19 (593).

Related ops:

- `1D` enables a choice cursor for the next message.
- `1E b rel16` jumps if the selected choice equals `b`.
- `1F u16,b` and `20` are probably the portrait or name box on and off. They usually surround a message.
- `17`/`18`/`19`/`1A`/`1B` control the window state.

Totals over the 91 EVENTGRP files: 8168 messages (one of them in the dead code of EVENT000) and 271521 text bytes including the FA bytes.

## Op table

`len` is the number of operand bytes after the opcode. `rel` marks a jump field, `ptr` marks a code-pointer field.

| op | len | meaning | handler |
|---|---|---|---|
| 00 | 0 | ret (pop call stack; empty → halt) | 8003AF98 |
| 01 | 2 | jmp rel | 8003AFFC |
| 02 | 3 | loop: cnt8, rel (jumps cnt-1 times) | 8003B01C |
| 03 | 2 | call rel | 8003B068 |
| 04 | 1 | wait n frames | 8003B0A0 |
| 05 | 0 | halt (re-runs itself) | 8003B0D4 |
| 06 / 07 | 2 | set / clear flag u16 (bitfield 0x80197AB4) | 8003B0E0 / 8003B114 |
| 08 / 09 | 4 | if flag u16 set / clear: jmp rel | 8003B148 / 8003B1A0 |
| 0A | 3 | wait until flag matches (unused) | 8003B1F8 |
| 0B / 0C | 2 | var[b] = b / var[b] += s8 (ctx+0x16C) | 8003B268 / 8003B284 |
| 0D / 0E / 0F | 4 | if var[b] == / != / >= b: jmp rel | 8003B2CC.. |
| 10 | 1 | goto EVENT file b (end) | 8003B360 |
| 11 / 12 | 1 | load b, mode 0/1 (0x8003E444; map or BGM?) | 8003B3B4 / 8003B400 |
| 13 / 14 | 2 | fade-like, waits | 8003B44C / 8003B4A8 |
| 15 / 16 | 5 / 6 | fade or colour, waits | 8003B508 / 8003B57C |
| 17 1A 1B | 0 | message-window state | 8003B5E8.. |
| 1C | var | message, until FA | 8003B688 |
| 1D | 0 | choice on | 8003B6F8 |
| 1E | 3 | if choice == b: jmp rel | 8003B728 |
| 1F | 3 | portrait/name? u16,b | 8003B75C |
| 20 | 0 | portrait off? | 8003B794 |
| 21 | 3 | wait condition | 8003B7B4 |
| 22 | 0 | wait | 8003B7FC |
| 23 | 2 | s8,s8, yields (unused) | 8003B81C |
| 24 | 2 | unknown | 8003B84C |
| 25 / 27 / 2E | 1 | unknown / actor delete? / unknown | |
| 26 | 5 | actor create? | 8003B8A0 |
| 28 | 2 | actor wait | 8003B910 |
| 29 | 3 | actor wait | 8003B960 |
| 2A / 2B | 1 | actor wait (same handler) | 8003B9B4 |
| 2C | 3 | actor move? b,s8,s8 | 8003BA04 |
| 2D 30 33 | 2 | unknown / set a sprite's static pose / actor dir? | |
| 2F | 5 | unknown | 8003BA9C |
| 31 | 2 | Start sprite animation b,b. Waits for the previous animation or movement to finish. | 8003BB20 |
| 32 | 3 | Set or clear sprite flags b,mask,on. Mask 0x04 loops the current animation. | 8003BB74 |
| 37 39 | 3 | unknown | |
| 34 | 3 | wait | 8003BBD0 |
| 35 / 36 | 1 | wait | 8003BC24 / 8003BC74 |
| 38 | 1 | end event (exit id; PC not advanced) | 8003BCF4 |
| 3A | 1 | actor list n, followed by n `3B` records | 8003BD4C |
| 3B | 6 | actor record b,b,b,b, ptr (pointer ignored when b0 = FF) | 8003BDC8 |
| 3C | 0 | wait/fade (0x8003A698) | 8003BE50 |
| 3D | 0 | yield to field, resume at ctx+8 | 8003BEF0 |
| 3E | 3 | actor b: script ptr | 8003BF28 |
| 3F | 0 | yield | 8003BF64 |
| 40 41 42 | 1 | unknown (40 also sets flag 0x800+b) | |
| 43 44 45 | 0 | unknown | |
| 46 4F | 3 | unknown b,u16 | |
| 47 48 49 | 1 | unknown (48 unused) | |
| 4A | 3 | Start XA playback when the preceding stream is idle | 8003C148 |
| 4B | 0 | Wait for XA playback to end | 8003C198 |
| 4C | 2 | Jump by the relative offset while XA playback is active | 8003C1D4 |
| 4D 4E | 1 | unknown | |
| 50 | 2 | copy 0x38-byte record b ← b | 8003C2B0 |
| 51 | 2 | u16 += s16 (money?); not a jump | 8003C304 |
| 52 | 2 | byte[b] += s8, 0..99 (items?) | 8003C35C |
| 53 | 1 | byte += s8, 0..100 | 8003C3AC |
| 54 | 6 | 3-way switch: rel, rel, rel (end) | 8003C3F4 |
| 55 | 0 | end event if 0x8003A930() == 0 | 8003C470 |
| 56 | 0 | end event (end) | 8003C4CC |
| 57 | 1 | scene/fade b, waits | 8003C4E4 |
| 58 | 34 | battle? ptr + 8 records `59 b b b` | 8003C538 |
| 59 | 0 | nop (record marker) | 8003C604 |
| 5A | 1 | unknown, yields | 8003C60C |
| 5B / 5C | 2 / 3 | wait | |
| 5D | 12 | unknown b,b,s16×5 | 8003C6D8 |
| 5E 5F 60 | 1 | unknown | |
| 61 62 63 | 2 | set resume ptr (ctx+8) | 8003C804 |
| 64 | 5 | callback u16,b,ptr | 8003C828 |
| 65 | 2 | callback ptr | 8003C86C |
| 66 | 3 | callback b,ptr | 8003C8A4 |
| 67 68 | 0 | yield | |
| 69 | 5 | b,u32 | 8003C920 |
| 6A | 2 | b,b, yields (battle wait) | 8003C950 |
| 6B 72 | 2 | s8,s8 | |
| 6C | 7 | b,b,b,u32 | 8003C9AC |
| 6D 76 74 | 1 | unknown (74 yields) | |
| 6E | 13 | b,b,b,u32,s16×3 | 8003CA10 |
| 6F 73 78 | 3 | unknown | |
| 70 | 2 | b,n: start the following 13/14/15/16 op without waiting, then skip it | 8003CAAC |
| 71 | 4 | switch on 0x80048CA4(): 1 → rel a, 2 → rel b, 0 → fall through | 8003CB18 |
| 75 | 6 | b,b,u32 | 8003CC10 |
| 77 | 12 | b,b,u32,s16×3 | 8003CC70 |
| 79 | 4 | loop idx8, cnt8, rel | 8003CD08 |
| 7A | 5 | b,u32 | 8003CD50 |
| 7B | 2 | if 0x8004ABE4(): jmp rel | 8003CD80 |

Never used in any file: 0A, 23, 48, 59 (other than inside 0x58 records), 5C, 61, 62.

## Validation (`python tools/evd.py check`)

- All 251 files (91 EVENTGRP and 160 BEVTGRP) decode with no unknown opcodes and no undecoded bytes.
- Every jump, call and pointer target falls on an op boundary, and no ops overlap.
- A linear walk ends exactly at EOF.
- Each of the 1552 uses of op 0x70 is followed by a fade op of exactly the length it skips.

## Known unknowns

- Most of the meanings marked "?" or "unknown" are guesses. The operand lengths do not depend on them: they come from the handler code and were confirmed by the validation above.
- Op 0x0A compares the flag bit with operand byte 1, which is the high byte of the flag id. This looks like a bug in the game, and the op is unused.
- After 0x38 the PC is left on the operand byte. This is harmless because the event ends.
