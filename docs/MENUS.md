# Menus — where the text lives and how to translate it

Investigation for the English menus (after build 0.3.0). Evidence screenshots are in
`work/ui/menu/`. Builder: `tools/menutext.py` (wired into `tools/build.py`; inserts `work/translation/en/labotxt.json`); battle-map boxes: `tools/terrain.py`, `tools/glyphlabels.py` (0.6.0); EXP / level-up windows `tools/levelup.py`, lab EXE strings `tools/labexe.py` (0.7.0).

## Summary

| Menu | Kind | Source | Recommended |
| --- | --- | --- | --- |
| Tutorial list (title > TUTORIAL), its sub-lists and help pages | SJIS text, LABO printer | `LABO.BIN/LABOTXT.TXT` lines 255..331 | **done in 0.5.0**: proportional English via the lab printer VWF (docs/VWF.md "Lab printer") |
| Lab screens (room names, descriptions, item names, scenario list, yes/no prompts, status) | SJIS text, LABO printer | `LABOTXT.TXT` lines 0..254, 332..915; format strings in the EXE pool 0x8019E000..0x801A0000 | LABOTXT inserted in 0.5.0 (not seen in game yet); EXE format strings still Japanese |
| Battle-map command menu (移動 攻撃 応戦 アイテム 待機 マップ兵器 回復 戦力) | **texture** | `SYSDATA.BIN/WINDOW_7.TIM` (copy in `LABO.BIN/WINDOW_7.TIM`) | redraw the 8 buttons in the TIM |
| Terrain info box while moving (回避率 / 消費移動力 / terrain name) | SJIS strings in the EXE, `draw_str` (= ui_str) | EXE 0x80044448.. (names), 0x800449B0.. (move cost), 0x80044A50 (回避率) | **done in 0.6.0**: ASCII in place (`tools/terrain.py`), section 3 |
| Chapter title cards (episode number + title) | Texture (map background) | `EMAP.BIN/EMAP101..180.GRP` strip 0 (4bpp text layer) | Bahnschrift Semibold with gray shading and a drop shadow (`tools/titlecards.py`), section 7 |
| Data Load progress | LABO printer and save metadata | `0x801A72C0` and the `LABOTXT.TXT` scenario list | English progress format in 0.10.4 (`tools/save_menu.py`), section 10 |
| Victory-condition cards (battle start) | **texture** | `SYSDATA.BIN/SSM.GRP` blobs 0-1 | **done in 0.9.0** (`tools/victorycards.py`), section 8 |
| Unit list / unit status labels | SJIS strings, lab printer | EXE pool 0x8019E768..0x8019F06C | **done in 0.9.0** (`tools/labstatus.py`), section 9 |
| Attack / item info panel: captions (攻撃 射程 ＥＰ 命中 / 残数 効果 範囲), attribute line, item names and help | captions: SJIS codes drawn glyph by glyph (0x8003D970); strings: `draw_str` | caption tables EXE 0x800476B4 / 0x800476D4; strings 0x8004669C, 0x80043B88, 0x80043E48 | **done in 0.6.0**: caption glyphs in spare FONT12 slots (`tools/glyphlabels.py`), strings in place (`tools/terrain.py`), section 4 |

## 1. LABOTXT.TXT (tutorial and lab text)

### Format

- `LABO.BIN` member `LABOTXT.TXT` (21970 bytes): plain Shift-JIS, one string per line,
  lines separated by CR LF, 916 lines + a last line `%%` (end marker, no CRLF).
- `￥` (SJIS 81 8F) inside a line is a line break (+16 px); `＊` (81 96) is a
  break of +12 px; `%s %d %D %p` are printf-style fields (only in lab messages).
- Loader `0x801C3240` (LABO code, part of the EXE image): loads `\labo.bin\labotxt.txt`,
  scans it **in 2-byte steps** for `0D 0A` (line count -> `0x801C74F8`) until `%%`,
  mallocs a copy (here at 0x8013D8F4, pointer 0x800566BC / 0x801C7500), turns every
  CR LF into `00 00` and builds a line-pointer table (malloc'd, pointer at
  `0x801C74FC`, here 0x80142EC4; line i at +4*i).
- Consequences: lines can change length freely and the file can grow (heap copy);
  only the line **order/count** is fixed. Every line must have an **even byte
  length** (2-byte scanning). Since 0.5.0 English is stored as ASCII *pairs* (2-byte units,
  odd runs padded with 0x7F) and drawn by the lab printer VWF, see docs/VWF.md.

Line map (index = line number, 0-based):

| lines | content |
| --- | --- |
| 0..29 | lab rooms: name / one-line description pairs, room help |
| 30..93 | item names (30..61) and item effect lines (62..93) |
| 94..144 | scenario titles (scenario list) |
| 145..170 | lab messages (`%s` fields, yes/no prompts, memory card messages) |
| 171..254 | 84 fixed lines of 21 full-width chars: a kanji grid (171..237) then blank lines of `　` — purpose unknown (character list?); keep as is |
| 255..260 | **tutorial top list** (6 items) |
| 261..293 | tutorial sub-list items (also used as the help page header) |
| 294..331 | tutorial help pages (`￥` = new line, 21 chars per line) |
| 332..915 | attribute names, unit strong/weak lines etc. |

### Renderer (LABO printer)

`0x801C3E70 printer(fmt, x, y, count, args...)` — unoptimised C, printf-like:

- reads the string as 2-byte codes (`lhu`, so code = lo | hi<<8 of the SJIS bytes);
- binary-searches the code in the LABO font table (`*0x801C74F4` = `LABO.BIN/FONTTBL.DAT`
  without its 4-byte header; `FONTTBL.DAT` = u32 count 1417 + sorted `{u16 code, u16 attr}`);
  not found -> `？` (code at 0x8019F1F0);
- glyph bitmap = `*0x801C74F0 + index*128` (16x16 4bpp), uploaded with LoadImage
  (`0x80019D1C`) into a 4bpp text canvas at VRAM (896 + x/4, 256 + y) that is
  shown full screen;
- advance: attr 1 (digits ０-９) = 8 px, everything else 12 px (+4 px catch-up when a
  12 px glyph follows a digit). x is only meaningful in 4 px steps (x/4 halfwords).
- the 1417 glyph bitmaps are built at load (`~0x801C3900`): for each FONTTBL code,
  `0x8003D8BC` (SJIS -> FONT12 glyph, the exe table 0x80046AF0) and expand 1bpp -> 4bpp.
  So the shapes come from `SYSDATA.BIN/FONT12.GRP`; which codes exist comes from FONTTBL.

Note: the "compiled switch at 0x801CFxxx" from VWF.md is not on this path; the
tutorial/lab text goes through FONTTBL.DAT.

Characters available as full-width: `A-Z 0-9 a-z ! # $ % & ( ) + - . / : ? @ ~` and
space (`　`), plus `、 。 ・ ー …`. Missing: `" ' , * ; < = > [ ] _` (render as `？`;
`＊` is a control code). Full-width lower case `ａ-ｚ` draws as **bold capitals**
(see `tuto_t1.png`, "Parameters"), so write everything in capitals.

### Tutorial top list (lines 255..260)

Caller `0x801A9714`: `for i < 6: printer(line[255+i], 106, 40 + 16*i, 0)` — fixed
positions, no box. Prototype (pointers redirected to new strings in free RAM,
`tuto_t1.png`, `tuto_jp.png` = original):

- full-width caps render correctly, 12 px per char, monospaced;
- longer strings do **not** shift other items and are not cut by a box; they are
  limited only by the screen frame (starts at x~300): **max 16 chars**
  (x = 106 + 12*n <= 298); "ABOUT VARS BASE" (15) fits;
- the yellow cursor underline is a fixed 135 px (x 102..236, ~11 chars) whatever the
  item length (measured on 4 items) — longer items just extend past it;
- the list is rendered when the menu opens (changing strings while it is shown has
  no effect until the menu is re-entered).

Sub-list (lines 261..293) and help pages (`tuto_sub_en.png`, `tuto_body_en.png`):
same printer; the selected sub-item string is also the page header. Help pages start
at x~42 and are cut at the screen frame: **21 full-width chars per line** (as in the
Japanese), ~9 lines per page. Unsupported characters show as `？`.

### Recommendation

1. Now: full-width caps in place via `tools/menutext.py`
   (`patch_tutorial_menu(data)` for lines 255..260; add more tables the same way for
   the sub-lists, room names, item names, scenario titles). Rebuild `LABO.BIN` with
   `tools/grp.py build` (size may grow; the copy is malloc'd). Keep lines <= 16 chars
   in the tutorial list, check each list's x position for the others.
2. Help pages / long descriptions: 21 monospaced caps per line is too tight for English
   (and lacks `, ' "`). Give the LABO printer a VWF: hook the glyph emit at
   `0x801C4D1C..0x801C4E34` (it LoadImages a whole 16x16 cell, so neighbouring
   glyphs overwrite each other — a VWF must compose a line in RAM and upload it, like
   the dialogue VWF), or teach the printer single-byte ASCII (it reads 2 bytes per char
   and the loader needs even-length lines, so pad odd lines with a no-op byte).
3. Cheap middle ground tested and **rejected as is**: setting FONTTBL attr = 1 on
   `Ａ-Ｚ` gives 8 px letters (data-only), but wide glyphs (M, N, O, W) are clipped
   by the next cell (`tuto_attr1.png`). It would work only with redrawn ≤7 px-wide
   capitals in FONT12 (shared with other screens).

## 2. Battle-map command menu — texture

Confirmed in game (first battle, player phase, `battle_cmd_ingame.png`): the menu
shows 移動/攻撃/応戦/待機/アイテム plates, and VRAM (768,256)..(831,511) holds
`SYSDATA.BIN/WINDOW_7.TIM` byte for byte (all 32768 bytes; the game loads it at
y=256, not at the y=0 in the TIM header). The LABO copy does not match (rows 128..159).

`SYSDATA.BIN/WINDOW_7.TIM`: 4bpp 256x256, header VRAM (768,0), CLUT (256,480). The command
buttons are pre-drawn labels in the column x 208..255, one per 16 px row from y 0:
移動 (Move), 攻撃 (Attack), 応戦 (Counter), アイテム (Item), 待機 (Wait),
マップ兵器 (Map weapon), 回復 (Repair), 戦力 (Forces). Each button ~48x15 px, embossed
kanji on a metal plate. Evidence: `battle_cmd_window7.png` (whole TIM, CLUT 0),
`battle_cmd_window7_crop.png` (button column, 4x). `LABO.BIN/WINDOW_7.TIM` is the
same image at VRAM (768,256) with different pixels only in rows 128..159 (the
YES/NO area); its button column is identical.

The strings 移動/攻撃/... found in the EXE belong to the lab/tutorial code (status
screen), not to the map menu.

Since v0.10.13, `tools/plates.py` uses the unlettered retail plate at (144, 144) for
the silver faces. React and Item keep their own bevels and take the shared center
from the blank plate. The English lettering uses navy ink, a dark upper-left rim,
and a bright lower-right rim from the retail palette to match the engraved effect.
MAP Wpn uses the compact bitmap font to fit its available width. The TIM retains
its dimensions, transparency, and palette. The HP/EP window and YES/NO tiles
share the texture and retain their retail pixels.

### v0.10.12 command plate image generation

The built-in image generator produced
`work/translation/en/command-menu/silver-face.png` using this prompt.

> Use case: retro game UI texture. Generate one original, blank, edge-to-edge cool silver hammered-aluminum surface for the face of a small tactical RPG command button. Flat front-on material swatch, muted blue-gray with soft pewter highlights. Broad diffuse light on the left and a smooth falloff toward medium gray on the right. Low-contrast irregular mottling should be large enough to survive reduction to a roughly 40-by-11-pixel texture. A few overlapping cloudy patches of slightly different silver tones with softly faceted contours, and restrained detail. Leave the entire face suitable for dark navy lettering. Fill the canvas solely with the continuous metal material. No letters, symbols, perspective, visible edges, frame, bevel, horizontal bands, brushed striations, grooves, repeating grid, specular glare, or background beyond the metal.

## Other graphics seen

- Chapter title card ("第1話" + title with furigana, `chapter_title_card.png`) is a
  picture, not text: EMAP.BIN/EMAP101..180, English since 0.9.0 (section 7).
- The title-screen menu (NEW GAME / DATA LOAD / TUTORIAL) is already Latin graphics.

## 3. Terrain info box (0.6.0)

Shown bottom-left while a unit moves. Drawn by `0x8003FC20(mode, id)` (mode 2 = terrain;
modes 0/1 are the two unit windows) into a 256x48 4bpp buffer (`*0x8019947C + 0x3000`,
128-byte rows), uploaded with LoadImage to VRAM (384, 96):

| row | content | how |
| --- | --- | --- |
| 0 | terrain name | `draw_str(buf, *(0x80044344 + 4*id), 11)`; 65-entry pointer table into 61 fixed 22-byte records at 0x80044448 (11 full-width chars, `　`-padded; record 0 is a joke "probably just flat ground"; records 2, 23, 31 are not referenced) |
| 16 | 回避率 label | drawn once when the buffers are made (0x8003FA8C): `draw_str(buf+0x800, *0x80044A10 = 0x80044A50, 3)` |
| 16 | evade value | per-terrain record `0x80044240 + 4*id`, byte 3 = index into 0x800449E8 (10 pointers to 3-char strings －２０ .. ＋２０, －－－); 3 glyphs + `％` with 0x8003D970, 8 px apart from x 44. Full-width signs/digits: left as is |
| 32 | move cost | byte 1 (signed; < 0 -> 9) indexes 0x80044988 (10 pointers): 消費移動力　１ (0, 1), ２ (2), 飛行型のみ (3..8), 通行不可 (9); `draw_str(buf+0x1000, p, 7)`, 14-byte strings |

`draw_str` is the resident ui_str since 0.3.0, so the fix is data only: `tools/terrain.py`
writes NUL-padded ASCII from `work/translation/en/terrain.json` (limits count*12 px:
names 132 px (widest used 86), label 36, cost 84). English: Evade / Move cost 1, 2 /
Flying only / Impassable. ui_str now clears its field first for English strings (see
docs/VWF.md); before that a shorter name drawn over a longer one mixed the two.

## 4. Attack / item info panel (0.6.0)

The panel under the weapon list (Attack, React) and the item list (Item):

```
weapon panel                     item panel
Atk  <atk>    Rng <range>                  Qty  <left>
EP   <ep>     Acc <acc>          Effect <n> Area <n>
Attr: Heat/Blade                 <item help line>
```

Captions are drawn glyph by glyph from `{u16 buffer offset, u16 SJIS code}` tables with
0x8003D970 (SJIS lookup in the glyph table 0x80046AF0, which is scanned for 0x600 entries):

- 0x800476B4 (8 entries, callers 0x80039B3C / 0x80039CAC): 攻撃 (x 0/12, row 0), 射程 (x 72/84),
  ＥＰ (x 0/12, row 16), 命中 (x 72/84). Values at x 32 / 100 (tables 0x800476EC / 0x800476F4).
- 0x800476D4 (6 entries, caller 0x80039E0C): 残数 (x 72/84, row 0), 効果 (x 0/12, row 16), 範囲 (x 72/84).

Each caption owns 28 px (the 16 px second glyph overwrites columns 12..15 of the first).
`tools/glyphlabels.py` composes the English caption (Atk, Rng, Acc, EP, Qty, Effect, Area)
from the Latin font into a 28x12 strip, stores it in FONT12 glyphs 243..255 (two per caption,
one for EP whose second entry becomes `　`; these 13 glyphs are spare copies of `　`: the
lookup always finds glyph 0 first, and event text cannot address 0xF3..0xFF), gives those
slots private codes (bytes F0 40..4C, not valid SJIS) in the glyph table and points the
caption tables at them. All 13 spare slots are now used; more captions would need glyphs
>= 1415 (blank in FONT12, but the lookup reads codes for them from the data after the table,
i.e. these caption tables) or real kanji slots. Note: `tools/font12.py` swaps the two bytes
of each row; the drawer reads row 2k = d[4k+3]<<8 | d[4k+2].

Strings in the panel, all `draw_str` (ui_str) with count 11, rewritten by `tools/terrain.py`:

- attribute line: 21 x 22-byte fields at 0x8004669C (属性：..., picked by 0x80014A98 from the
  weapon's attribute byte), callers 0x8003A274 / 0x8003A438. The lab code (0x801B00B8,
  0x801B0328, 0x801B72E0) uses the same lookup, so the English is kept at an even length
  (lab printer ASCII pairs). Terms from the lab glossary: "Attr: Heat/Blade".
- item names: 32 x 22 bytes at 0x80043B88 (0x80014B00; item list 0x80039DDC, panel 0x8003A53C);
  item help lines: 32 x 22 bytes at 0x80043E48 (0x80014B28, panel 0x8003A54C). English from
  labotxt.json rows 30..93 where the Japanese matches; the four EXE-only help lines
  (行動回数を増やす, 仲間の攻撃力/防御力/命中率を上げる) translated new.

Still Japanese on the battle map: the evade value table stays full-width (digits). The level-up /
EXP window is English since 0.7.0 (section 5).

## 5. EXP / level-up windows (0.7.0)

Pointer table 0x8004C2EC (11 entries) -> strings 0x8004C318..0x8004C39F, referenced only by two
functions, both drawing with `draw_str` (= ui_str, ASCII OK), so the fix is data only
(`tools/levelup.py`, `work/translation/en/levelup.json`):

- `0x8004AEA8` EXP window after an attack (256x48 buffer, LoadImage to VRAM (448, 0)): row 0
  経験値 (EXP gained) + number at x 44 (4 digits), row 16 ＣＰ (CP gained, only if > 0), row 32
  レベル..に成長しました (level-up line, only on level-up) + level at x 46 (2 digits). Count 0.
- `0x8004B22C` stats window on level-up (256x128): row 0 レベル with **count 3** at x 72 (so the
  first word must fit 36 px) + level at x 116; rows 16/32 ＨＰ/ＥＰ old value x 32, ↓ (C39C,
  kept) at x 72, new value x 100; then either 攻撃/防御/命中 rows (old x 40, new x 108) or
  パワー振り分け値 (row 64, values row 80); row 112 次のレベルまで + number at x 92 (5 digits).
- Numbers come from `0x8003DB0C(dst, value, digits)`: digit cells 8 px apart, but each is a full
  16x16 cell written (not OR-ed) by 0x8003D970, after the string. Text after a number must start
  at >= x + 8*digits + 8 (EXP/CP row: 84, level row: 70). ui_str pads cheaply with `81 40`
  (12 px per 2 bytes).
- English: "Gained [n] EXP", "Gained [n] CP", "Level [n] reached!", HP, EP, Atk, Def, Acc,
  "Power to Assign", "To next level".
- Test without a fight: `python tools/lvprobe.py work/ui/levelup` (in a battle) runs both functions
  on the emulated CPU with a forced record at 0x8019DFA4 (+0 = level-up kind: 1 = Atk/Def/Acc rows,
  other = Power to Assign; +1 level; +2 EXP) and renders the buffer (*0x8019BED8, 16 KB malloc'd by
  0x8004AEA8) — `v070_probe_*.png`. The result state machine is 0x8004ACE0 (state byte 0x8019BE47).
- First battle hint: Move then Attack next to the left enemy did not accept circle (attack refused?);
  a real EXP window was not reached.

## 6. Other EXE strings (`exe_strings.json`, 175 rows) — renderer per row (0.7.0)

Classified by xref of each string (or its pointer) to the call that draws it:

| rows | renderer | status |
| --- | --- | --- |
| 0x8004C340, C37A, C38C (+ the other level-up strings) | ui_str | inserted (section 5, `tools/levelup.py`) |
| 17 lab messages / labels in the pool 0x8019E3C8..0x8019F05C (incl. the 3 format-string tails, replaced whole via `full_*`) | lab printer 0x801C3E70 directly (`lui/addiu a0` + `jal 0x801C3E70`) | inserted as ASCII pairs (`tools/labexe.py`); width checked, **not seen in game** (lab screens need a save past chapter 1) |
| 0x801C78E0 | original library renderer 0x801CF520 | left Japanese |
| Opening prologue and unit blurbs, originally 0x801C7CF8..0x801C8FC0 | relocated English captions and Fusion Pixel sprites | translated in 0.10.11 (see `docs/OPENING.md`) |
| library menu 0x801F4F98..0x801F509C | 0x801CF650 | not ASCII-capable, left |
| 0x801F50B0..0x801F5510 (digest titles), 0x801F7460.. (series), 0x801F75E8.. / 0x801F7E4C.. (movie / sound test lists) | no direct reference (tables walked by the library code, 0x801E227C / 0x801E1E60 / 0x801E1AC4) | renderer not identified, left |

## 7. Chapter title cards (0.10.5)

The full-screen card before each scenario ("第1話" + title with furigana over the sepia VARS logo)
is a map background loaded by event op 12 (EMAP; op 11 = TMAP) -> 0x8003E444 (name
`\emap.bin\emapNNN.grp` / `\tmap.bin\tmapNNN.grp`, number = the op byte; EVENT001 `12 65` =
EMAP101, EVENT101..130 load the side cards EMAP151..180), uploaded by 0x8003E55C (LoadImage, ra 0x8003E5FC;
trace `work/ui/titles/trace3`: f4389, strips at VRAM (512,0) 64x256, (640,0) and (768,0) 128x256).

`EMAPnnn.GRP` / `TMAPnnn.GRP` member = small sub-archive: `u32 offset[4]` (first = 0x10), then
- sub0: LZ (decompressor 0x80014BAC, `tools/bslz.py`): 4 width codes (strip width = 0x40 << c
  halfwords), 4 records `{u16 x, y, w, h, u32 offset}` at +4 (offset at +0x0C + 12*i), strips of
  256 rows; uploaded to VRAM x = 512 + 128*i, y 0.
- sub1: LZ tile map + palettes; palette block at +0x5584 (4 x 16 colours) is uploaded to VRAM
  (0, 484) by 0x8003F5C4. Palette 0 is the CLUT of the text layer.
- sub2 (0x1000) / sub3 (0x100): raw, all zero in the cards.

Cards: EMAP101..149 = 第1話..第47話 (EMAP123 / 124 are a second 第21話 / 第22話: alternate route,
labotxt rows 117/118), EMAP150 = 最終話, EMAP151..180 = the 30 side scenarios (no number). In
all 80 cards strips 1-2 (VARS logo) are identical; strip 0 is the **text layer**: 4bpp 256x256,
drawn at screen (32, 8); index 0 transparent, 1 = shadow 0x0421, 15 = white, 3..14 anti-alias
greys/browns. Some cards have 0x0000 (transparent) at palette index 1.

`tools/titlecards.py` rasterizes Bahnschrift Semibold at 19 px for the episode label and up to
27 px for the title. Titles are centered on layer x 128 and y 127 and wrap as needed. Explicit
line breaks in `work/translation/en/titlecards.json` stay in place. The 4bpp palette provides
a near-white-to-gray vertical gradient, antialiased edges, a one-pixel outline, and an offset
shadow. The title shadow sits two pixels down and right, and the episode label shadow sits
one pixel down and right. The palette leaves index 0 transparent. The font is available to the build through
`BRAVE_TITLE_CARD_FONT` or the system Windows Fonts directory. The disc contains the raster
layer. The builder preserves the retail EMAP extent. When the shaded lettering pushes a
card over its original sector allocation, the build searches more matches in the native LZ window.
All 80 cards were checked for fit. The Episode 3 card was captured during normal play in
DuckStation. [Episode 3 screenshot](../work/ui/titles/v0104_episode3_b.png).

## 8. Victory-condition cards (0.10.7)

At the start of each battle a 256x256 sprite "戦闘勝利条件" (with furigana) + the condition is drawn
over the map, then BATTLE START. Loader `0x8003A7E4(n, ...)`: `\sysdata.bin\ssm.grp`, blob n-1
(LZ, `tools/bslz.py`) = a 4bpp 256x256 TIM; CLUT row 0 (+0x14) -> VRAM (0, 481) via 0x8003F5C4,
pixels (+0x220) -> VRAM (896, 256) (LoadImage, ra 0x8003A878; trace `work/ui/titles/trace5`, f81).
`SSM.GRP` = `u32 offset[7]` + 7 LZ blobs:

| blob | content |
| --- | --- |
| 0 | 戦闘勝利条件 / すべての敵を倒せ！ (defeat all enemies) |
| 1 | 戦闘勝利条件 / 隊長機を破壊せよ！ (destroy the enemy leader unit) |
| 2..6 | BATTLE START, STAGE CLEAR, GAME OVER, TRAINING START, TRAINING END (already Latin) |

`tools/victorycards.py` draws both conditions from `work/translation/en/victory.json` in
Bahnschrift Bold. It uses the episode-card text rasterizer and 4bpp palette for the vertical
gradient, outline, and shadow over transparent pixels. The heading is 19 px at texture x 9,
y 78. The two 30 px condition lines start at x 9, y 106 and y 139. The sprite begins at screen
x 32, y 0. The build replaces each condition card's pixel data and first CLUT row within the
original `SYSDATA.BIN` disc extent. Both 256×256 textures were verified pixel for pixel in
DuckStation after the game decompressed and uploaded them.

## 9. Unit list / unit status labels (0.9.0)

The battle-map unit list (Triangle on the map) and the unit status screen (Circle on a unit in
the list; Right = weapon page) are drawn by lab code (0x801BD8xx..0x801BE8xx) with the lab
printer 0x801C3E70, from SJIS strings in the EXE pool 0x8019E700..0x8019F06C. So, like
`tools/labexe.py`, the fix is data only: `tools/labstatus.py` writes ASCII pairs in place
(`work/translation/en/labstatus.json`, 32 strings). Positions (from the call sites):

| screen | string | x (value x) | English |
| --- | --- | --- | --- |
| list header | 0x8019EF28 レベル　%d | 144 | Level %d |
| list rows | 0x8019E790 / E798 ＨＰ ＥＰ | 0 / 110 | HP / EP |
| list page 1 | 0x8019E768 / E778 / E780 攻撃 防御 命中 | 24 / 88 / 152 (56 / 120 / 184) | Atk / Def / Acc |
| list page 2 | 0x8019EF34 移動 (+ 待ち時間, 0.7.0) | 24 (56) | Move |
| list page 3 | 0x8019EF3C 応戦%p%p%s | 24 | React%p%s (%p = +4 px; JP had 2) |
| list page 4 | 0x8019EF48 経験値, 0x8019EF50 次まで | 24 (68), 116 (164) | EXP, Next |
| status | 0x8019EFE4 攻撃￥防御￥命中￥移動￥￥属性 | 24 (96) | Atk/Def/Acc/Move//Attr |
| status | 0x8019F018 応戦方法 | 164 | Reaction (8 bytes; "React mode" does not fit) |
| status | 0x8019EF48 経験値, 0x8019F024 あと　…%d, 0x8019F044 あと　…－－－ | 164 (204 / 260) | EXP, Next + 6 x 　 + %d (number at x 260 as before) |
| status | 0x8019F06C ＨＰ回復能力 | 72 | HP Recovery |
| weapon page | 0x8019EF7C 武器・必殺技 | 220 | Weapons |
| weapon page | 0x8019EF8C レベル￥攻撃￥命中￥消費ＥＰ￥射程￥属性 | 184 (260) | Level/Atk/Acc/EP/Range/Attr |

Also translated (same pool, lab screens, width <= the Japanese, **not seen in game**): maintenance
room 0x8019E894 / E89C / E8E0, weapon mod room E904 / E924 / E938, item factory EADC / EB1C / EB24
/ EB2C, sortie EB8C / EB98 / EBA8 / EBC0 / EBC8. Kept: dash / slash / arrow strings, and
0x8019EAFC 範囲　　　　効果%p　　　　残り (item factory; three fixed columns that English cannot hit
within the byte budget, needs a look in game). The layout model of the module: an English run
advances by the Fusion widths, the next SJIS glyph starts at the next 4 px boundary (VWF hook) and
moves 12 px, %p adds 4; 'limit' / 'align' in the JSON are asserted at build time.
`tools/hotlabstatus.py` writes the strings into the running game for a quick test.

## 10. Data Load progress (0.10.4)

The progress row uses the save's scenario and route metadata. `tools/save_menu.py` updates the
row renderer at `0x801A72C0` to pass the episode number and the existing `LABOTXT.TXT` title
to the game's proportional printer. The format is `Up to Ep. %d: %s`, with the title displayed
by itself when the native display number is zero or negative. The original time renderer
starts at `0x801A7330`. The build allows 201 px before the timer and bounds the translated row
at 194 px, including native digit spacing. The patch changes the row renderer and leaves the
memory-card format and file-reading code intact.

Verified on a copy of an existing card in DuckStation. The save displayed `Up to Ep. 2:
The Brave's Mission` alongside `07:29:51` and loaded into Episode 3.
[Data Load screenshot](../work/ui/titles/v0104_saved_episode_b.png).

## 11. VARS Base map (0.10.15)

The location header and numbered floor use the native lab printer. The English
strings occupy their existing slots at `0x8019E3F4` and `0x8019E424`. The base
heading is centered over its window. The floor draw call at `0x801A2240` writes
one Latin digit from the native floor index, so the label is drawn entirely in
the shared proportional font.

Map room names come from the even-numbered `LABOTXT.TXT` rows 0 through 26.
The builder limits each name to 88 px inside the 100 px room window. The shorter
`Command Room` label measures 77 px. The description retains its own text row.
The EXE and archive sizes stay fixed, and the change uses the existing PS1
text renderer and archive loader. Physical PlayStation verification remains open.

DuckStation rendered the VARS Base heading, `Floor 3`, Command Room and its help
text together. [Base map screenshot](../work/ui/menu/v01015-vars-base-0.png).
