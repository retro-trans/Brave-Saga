# Changelog

## 0.8.1 — 2026-12-05 (public release)

- Published the cumulative fixes from local build 0.10.15 as the successor to
  public release 0.8.0. Updated the in-game title credit to v0.8.1.
- Withdrew the former v0.10.15 release and its Automatic route.

## 0.10.15 — 2026-12-05 (local build)

- Translated the VARS Base heading and the numbered floor label on the base map.
- Fitted Command Room and four other room names to the existing window.
- Verified the Floor 3 Command Room view in DuckStation and confirmed that the
  retail Xdelta patch reproduces the complete test disc.
- Packaged the full patch for Retro Trans Automatic and manual installation.

## Retro Trans Automatic for v0.8.0 — 2026-12-04

- Registered the Japanese PS1 disc `SLPS-01756` and added the existing English
  patch to the Automatic catalog with a verified release manifest.
- Preserved the published Xdelta asset and its source and target image hashes.
- Verified a public catalog refresh, automatic patch download, and BIN/CUE output
  from the original Japanese disc.

## Toolchain publication — 2026-12-04

- Published the disc, archive, script, graphics, and debugging tools with a
  public extract, edit, and rebuild walkthrough.
- Added `--dialogue-only` test builds for contributors using their own disc.

## Public release v0.8.0 — 2026-12-04

- Reconstructed the v0.8.0 translation from its historical build manifest
  and surviving build files for SLPS-01756. Used the current title credit layout
  to place `github.com/retro-trans` and `v0.8.0` below SAGA and above Start.
- Packaged the full Xdelta patch, instructions, build manifest, and SHA-256
  checksums in the [GitHub release](https://github.com/retro-trans/Brave-Saga/releases/tag/v0.8.0).

## 0.10.14 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.14).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.14.xdelta`.

- Removed the stray lettering along the bottom of the opening starfield and
  preserved the centered “FOR THE 21ST CENTURY…” card.
- Added a shadowed “Press START to skip” prompt during skippable battle
  animation. The prompt clears before the results screen.
- Verified the opening, battle prompt, and normal battle results in DuckStation.
  The retail Xdelta round trip reproduced the test disc byte for byte.

## 0.10.13 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.13).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.13.xdelta`.

- Restored the original silver texture on all eight command buttons using the
  unlettered retail plate. React and Item keep their own edge bevels.
- Gave the English letters a dark upper-left rim and bright lower-right rim
  using the retail palette to reproduce the engraved look.
- Verified the command menu in DuckStation and matched the texture uploaded
  by the native disc loader byte for byte. The retail Xdelta round trip passed.

## 0.10.12 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.12).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.12.xdelta`.

- Replaced the striped fill on all eight battle command plates with a generated
  silver texture. The original palette, bevels, and transparency are preserved.
- Centered the English lettering and set MAP Wpn in a compact font so the full
  label fits inside the plate.
- Verified the battle menu and its native texture upload in DuckStation. The
  retail Xdelta round trip reproduced the test disc byte for byte.

## 0.10.11 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.11).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.11.xdelta`.

- Translated the opening narration and all eleven robot profiles. The English
  captions retain the original timed fragments and use the proportional Fusion
  Pixel font over the scene.
- Generated eleven English wordmarks and converted them to the game's original
  TIM sizes and palette format. The artwork uses the project's English naming,
  including Exkaiser and Da-Garn X.
- Checked the timed narration, the Da-Garn X wordmark, and its three-line profile in DuckStation.
- Verified the retail Xdelta round trip. The changes fit the existing executable
  and title archive extents.

## 0.10.10 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.10).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.10.xdelta`.

- Redrew the GitHub credit and version in bright white, using the proportional
  12px Fusion Pixel font for clearer lettering at the game's native resolution.
  Both lines sit beneath the right side of the logo, above the Start prompt.
- Verified both lines in DuckStation at 320×240 with the Start prompt visible.
  Only title texture sectors changed, and the retail Xdelta round trip matched byte for byte.

## 0.10.9 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.9).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.9.xdelta`.

- Fixed the Episode 3 flashback freeze before Deckerd speaks to Yuta. The scene now
  starts the next pose after the previous animation finishes, then enables looping.
  This order applies to all four Deckerd pose transitions in the flashback.
- Reproduced the blocked animation state in DuckStation with the old command order.
  The new order displayed Deckerd's line and accepted input to continue to Yuta's reply.
- Verified the retail Xdelta round trip. The disc update uses existing event opcodes
  and preserves the executable and disc layout from v0.10.8.

## 0.10.8 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.8).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.8.xdelta`.

- Pressing Start now works during the entrance as well as the attacks. It skips hidden rendering
  and battle voice waits and advances the existing combat logic to the ordinary results.
- The same attack reached results about 0.66 seconds after Start in DuckStation, down from
  3.15 seconds with the previous shortcut. HP, EP, and EXP matched, and normal confirmation worked.
- Checked Start during active battle speech and replayed a defeat with the defender at reduced HP.
- Verified the retail Xdelta round trip.

## 0.10.7 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.7).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.7.xdelta`.

- Redrew both victory-condition textures in Bahnschrift Bold with a white-to-gray gradient,
  a dark outline, and a drop shadow over the transparent battle-map overlay.
- Verified both textures through the native loader in DuckStation and checked the retail
  Xdelta round trip.

## 0.10.6 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.6).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.6.xdelta`.

- Added a light-to-dark gradient and a one-pixel drop shadow to the shared proportional
  English font used by dialogue, gameplay UI text, and the lab and Data Load screens.
  The gradient follows the game's existing text color for each palette.
- Checked the dialogue and Data Load screens in DuckStation and compared the native gameplay
  UI renderer's pixels against the expected gradient and shadow.
- Verified that applying the Xdelta patch to the retail disc reproduces the test image byte for byte.

## 0.10.5 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.5).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.5.xdelta`.

- Added a white-to-gray vertical gradient and a dark offset shadow to the lettering on all
  80 episode and side-story cards, using Getter Robo Daikessen as the visual reference.

## 0.10.4 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.4).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.4.xdelta`.

- Translated the Data Load progress row, including the episode label and Japanese suffix.
  The row uses the episode and title from each save and keeps the play timer in its own column.
- Redrew all 80 episode and side-story title cards in antialiased Bahnschrift Semibold.
  The Episode 3 title, "Shunpei and Yuta", fits on one line.
- Loaded an existing Episode 2 save in DuckStation and verified both the Data Load row and
  the Episode 3 card. Applying the Xdelta patch to the retail disc reproduces the test image byte for byte.

## 0.10.3 — 2026-12-03 (local test build)

Output: `work/output/Brave Saga (English v0.10.3).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.3.xdelta`.

- Moved the GitHub credit and version into the empty lower-right space of the title logo,
  right-aligned on two lines above the Start prompt. Restored the title art below the copyright.
- Verified the placement in DuckStation and confirmed that the retail Xdelta patch reproduces
  the test image byte for byte.

## 0.10.2 — 2026-12-02 (local test build)

Output: `work/output/Brave Saga (English v0.10.2).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.2.xdelta`.

- Press **Start** during an in-engine attack or counterattack animation to skip ahead to
  the battle results. The game runs its existing combat updates and restores normal pacing
  for the results and their confirmation. See `docs/BATTLE_ANIMATION.md`.
- Replayed the same fight in DuckStation with and without Start. HP and EP matched for both
  units, including the enemy counterattack. The skip reduced the wait for results from 509
  to 191 VBlanks in that exchange.
- Updated the title-screen credit and verified that applying the Xdelta patch to the retail
  disc reproduces the test image byte for byte.

## 0.10.1 — 2026-12-02 (local test build)

Output: `work/output/Brave Saga (English v0.10.1).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.1.xdelta`.

- Press **Start** during an FMV to skip it, including on the first viewing. The movie uses the
  game's original stop and cleanup path. Holding Start into a movie lets it continue until a new
  press.
- Verified first-view skipping at 1× and 2× in DuckStation, followed by complete playback of
  another movie. Skipped the startup movie on a cold boot and returned to the title screen.
  Updated the title-screen credit and verified the retail Xdelta round trip.

## 0.10.0 — 2026-12-02 (local test build)

Output: `work/output/Brave Saga (English v0.10.0).bin/.cue` and
`work/output/patches/Brave-Saga-EN-v0.10.0.xdelta`.

- Reviewed all 51 PlayStation movies. Added 147 English subtitles across 46 movies for
  transformation calls, introductions, title text, and the three songs. The cue manifest is
  `work/translation/en/movies.en.json`.
- Movies use centered 16 px Arial Bold with a black glyph outline over the picture. Lyrics
  carry music notes. When dialogue overlaps a sung phrase, the lyric moves to the top.
- Patched STRv2 video in place with `tools/movies.py` and `tools/MovieOverlay.java`. Each frame
  stays within its retail chunk count and each movie's retail MDEC command limit. XA audio,
  interleave, video sector order, and movie file extents retain their retail values.
- Verified all 28,427 movie frames and all 45,627 changed movie sectors. VBS61 at 1× and VBS22
  at 2× played through in DuckStation. Updated the title-screen credit to v0.10.0.
- VBS20's name call was recovered from isolated audio. VBS27's two calls rely on the animation
  and stock phrases. Some lyrics are timed approximately where effects obscure the vocals.
  See `docs/MOVIES.md` for coverage, review notes, and hardware verification status.

## 0.9.0 — 2026-12-02 (local test build, not released)

Output: `work/output/Brave Saga (English v0.9.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.9.0.xdelta` (0.8.0 now kept only as a patch).

- **Chapter title cards in English** (all 50 episodes + the 30 side scenarios): the card is a map
  background, EMAP.BIN/EMAP101..180, whose first VRAM strip is a 4bpp text layer. New LZ codec of
  the game's decompressor 0x80014BAC (`tools/bslz.py`, round-trip checked);
  `tools/titlecards.py` redraws the layer: "Episode N" / "Final Episode" (Fusion Pixel x2, bold)
  and the title (x3, bold, 1-3 lines, centred), white with the dark shadow, no furigana; data
  only. Titles from labotxt rows 95..144, fuller where the card has room (e.g. "Secret of the
  Ghost Ship", "Operation World Conquest"); EMAP123/124 are the alternate-route Episode 21/22; the
  30 side titles are new (`work/translation/en/titlecards.json`). docs/MENUS.md section 7.
- **Victory-condition cards in English**: SYSDATA.BIN/SSM.GRP blobs 0-1 (the only two in the game):
  "Victory Condition" + "Defeat all enemies!" / "Destroy the enemy leader!", white with the dark
  outline like the original (`tools/victorycards.py`, `work/translation/en/victory.json`; data
  only). BATTLE START / STAGE CLEAR / GAME OVER / TRAINING cards were already Latin. Section 8.
- **Unit list and unit status screen in English**: they are lab-printer strings in the EXE pool
  (0x8019E768..0x8019F06C), rewritten in place as ASCII pairs (`tools/labstatus.py`,
  `work/translation/en/labstatus.json`, 32 strings; data only): Level, HP/EP, Atk/Def/Acc, Move,
  React, EXP, Next, Attr, Reaction, Weapons, EP/Range, HP Recovery; numbers keep their columns
  (checked at build time). The same pool's short labels of the maintenance room, weapon mod room,
  item factory and sortie screens are translated too (width <= the Japanese). Section 9.
- Debug tools: `tools/fasttrace.py`, `tools/playto.py`, `tools/cardprobe.py`, `tools/hotlabstatus.py`
  (docs/debug_tools.md). xdelta is larger (5.9 MB) because the 80 re-packed cards shift EMAP.BIN.
- Verified in DuckStation, new game on the built disc: title credit v0.9.0
  (`work/ui/titles/v090_title.png`), the Episode 1 card (`v090_card_ep1.png`), the first battle's
  "Victory Condition / Destroy the enemy leader!" card (`v090_victory_card.png`), the unit list
  (all 4 pages) and the unit status screen with its weapon page (`work/ui/status/v090_*.png`).
  The "Defeat all enemies!" card was loaded through the game's own loader on the emulated CPU and
  rendered from VRAM (`tools/cardprobe.py`, `v090_probe_victory1.png`).
- Not verified in game: the other 79 title cards (same code and layout; previews checked), the
  "Defeat all enemies!" card on screen, the status screen's max-level variant ("Next ---"), the
  lab screens' labels (need a save past chapter 1).
- Still Japanese: library/encyclopedia, ending credits, the evade value digits (full-width), the
  item factory column caption 0x8019EAFC.

## 0.7.0 — 2026-12-02 (local test build, not released)

Output: `work/output/Brave Saga (English v0.7.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.7.0.xdelta` (0.6.0 now kept only as a patch).

- **EXP / level-up windows in English**: "Gained [n] EXP", "Gained [n] CP", "Level [n] reached!",
  and the stats window (Level, HP, EP, Atk, Def, Acc, "Power to Assign", "To next level").
  The 10 strings (0x8004C318..) are read only by 0x8004AEA8 / 0x8004B22C, which draw them with
  `draw_str` (= ui_str), so they are rewritten in place as ASCII (`tools/levelup.py`,
  `work/translation/en/levelup.json`; data only). The numbers are drawn afterwards as 16 px
  cells that overwrite, so the text after a number is placed past them (full-width space
  `81 40` as a cheap 12 px step); the layout is checked at build time.
- **17 lab EXE strings** (pool 0x8019E3C8..0x8019F05C: prompts such as "Make this item?",
  "Deploy with this team?", the parameter help, "Unit Status", and 3 `%s` format strings
  replaced whole) inserted as ASCII pairs; each one is passed straight to the lab printer
  0x801C3E70 (`tools/labexe.py`). Width-checked, not seen in game (lab needs a later save).
- Renderer of every `exe_strings.json` row classified (docs/MENUS.md section 6). Left
  Japanese: library/encyclopedia strings (renderers 0x801CF3AC / 0x801CF520 / 0x801CF650, the
  SJIS->glyph switch, not ASCII-capable) and the digest / series / movie / sound-test tables
  (renderer not identified).
- Verified in DuckStation: the game's own window code run on the emulated CPU in the first
  battle with a forced level-up record (`tools/lvprobe.py`; `work/ui/levelup/v070_probe_*.png`:
  EXP window with level line, both stats-window variants), title credit v0.7.0
  (`v070_title.png`). The final build differs from the probed one only in the lab pool.
- Not verified in game: the EXP window after a real attack (the attack command did not
  accept input during the test), the CP row (same layout as the EXP row), the lab strings.
- Still Japanese: library/encyclopedia, ending credits, chapter title cards, the evade
  value digits (full-width).

## 0.6.0 — 2026-12-02 (local test build, not released)

Output: `work/output/Brave Saga (English v0.6.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.6.0.xdelta` (0.5.0 now kept only as a patch).

- **Terrain info box in English** (shown while moving): 61 terrain names, "Evade",
  "Move cost 1/2", "Flying only", "Impassable". They are SJIS strings in the EXE drawn by
  `draw_str` (= ui_str), so they are rewritten in place as ASCII (`tools/terrain.py`,
  `work/translation/en/terrain.json`; data only). Widest name 86 px (field 132).
- **Attack / item panel in English**: captions Atk, Rng, EP, Acc, Qty, Effect, Area. They
  are drawn glyph by glyph from SJIS code tables (0x800476B4 / 0x800476D4), so each caption
  is composed from the Latin font into spare FONT12 glyphs 243..255 (copies of the blank,
  unreachable by the lookup) with private codes in the EXE glyph table (`tools/glyphlabels.py`;
  data only, SYSDATA/FONT12.GRP + EXE). Also in that panel: the attribute line
  ("Attr: Heat/Blade", lab glossary terms), the 32 item names and 32 item help lines
  (English from the lab translation, 4 help lines new).
- **ui_str fix**: an English string with a field width now clears its field before drawing
  (the Japanese strings were space-padded and overwrote it). Without it, a redrawn terrain
  name or move-cost line showed the old text under the new one. Japanese strings unchanged;
  resident code still inside 0x8000E800..0x8000FA40 (ui_str ends 0x8000F2C4).
- Verified in DuckStation (first battle; `work/ui/terrain/v060_*.png`): terrain box on
  Concrete / Kaihin Dome and back (clean redraw), widest name (RAM test), item panel
  (Self Recover, Qty/Effect/Area, "Heals own HP"), React weapon panel (Atk/Rng/EP/Acc,
  "Attr: Heat/Blade"), title credit v0.6.0. The panel captions, attribute and item strings
  and the ui_str change were first tested hot-patched in RAM, then the built disc was
  replayed to the first battle.
- Not verified in game: most terrain names (only those on the first map), the attribute
  strings in the lab (same table, lab printer; kept at even length for ASCII pairs).
- Still Japanese: level-up/EXP window (0x8004C318..), EXE format strings used by the lab,
  ending credits, EXE UI/prologue/encyclopedia strings, chapter title cards.

## 0.5.0 — 2026-12-01 (local test build, not released)

Output: `work/output/Brave Saga (English v0.5.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.5.0.xdelta` (0.4.0 now kept only as a patch).

- **Lab printer VWF**: the LABO printer (0x801C3E70, all lab and tutorial text) now draws
  proportional English. English is stored as ASCII *pairs* (2-byte units, odd runs padded
  with 0x7F) so the loader, the typewriter index and `%s` handling keep working unchanged;
  hook at 0x801C4A70, resident code/buffers at 0x8000F400..0x8000FA40 (`tools/vwf.py`
  LAB_ASM; docs/VWF.md "Lab printer"). Japanese glyphs still go through the original path.
- **Lab/tutorial text inserted**: all 809 translated rows of `labotxt.json` go into
  LABO.BIN/LABOTXT.TXT (`tools/menutext.py`, replaces the 0.4.0 full-width capitals). Rows
  171..254 (kanji grid / spare rows) and the `%%` end marker are kept byte for byte.
- Width check (`python tools/menutext.py check`): lists <= 123 px (bar 135), help pages
  <= 213 px (limit ~250), lab messages within the Japanese width. Wider than the Japanese
  and not yet seen in game: room names 2, 4, 18 (<= 98 px) and the attribute names
  334..659 (e.g. "Blade" 27 px where the kanji was 12 px, at most 53 px).
- Verified in DuckStation: tutorial top list, sub-lists (System & Terms, Commands), help
  pages (Active Turn, Attack; typewriter, up to 9 lines), and a RAM-injected test line
  mixing English, katakana and digits (`work/ui/menu/v050_*.png`).
- Not verified in game: the lab screens themselves (rooms, items, scenario list, messages,
  `%s` with ASCII names, resist/weak lines) — they need a save game past chapter 1.
- Still Japanese: EXE format strings used by the lab (pool 0x8019E000..0x801A0000), ending
  credits (EDSTRING.TXT), EXE UI/prologue/encyclopedia strings, terrain info box.

## 0.4.0 — 2026-12-01 (local test build, not released)

Output: `work/output/Brave Saga (English v0.4.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.4.0.xdelta` (0.3.0 now kept only as a patch).

- **Battle command menu in English**: the 8 label plates of SYSDATA.BIN/WINDOW_7.TIM
  (Move, Attack, React, Item, Wait, MAP Wpn, Repair, Forces) are redrawn in the plate's
  own ink and shading (`tools/plates.py`; data-only).
- **Tutorial menu in English** (full-width capitals in LABO.BIN/LABOTXT.TXT, drawn by the
  lab printer 0x801C3E70; `tools/menutext.py`). Verified in game.
- Menu system mapped (`docs/MENUS.md`): LABOTXT.TXT holds all lab/tutorial text, line
  pointer table built at load (lines may change length; even byte lengths only); its
  printer needs a VWF for normal English text.
- Translated and staged, **not yet inserted** (renderer work needed first):
  lab/base text (`work/translation/en/labotxt.json`, 809 lines + 65 terms), ending
  credits (`edstring.json`, 347 lines), EXE UI/prologue/encyclopedia strings
  (`exe_strings.json`, 175 strings with byte budgets).
- Glossary: series title 勇者聖戦バーンガーン = "Brave Holy War Baan Gaan".
- Verified in DuckStation: tutorial menu, and the first battle's command menu with the
  English unit window. Still Japanese there: the terrain info box shown while moving
  (evade %, move cost, terrain name).

## 0.3.0 — 2026-12-01 (local test build, not released)

Output: `work/output/Brave Saga (English v0.3.0).bin/.cue`; patch
`work/output/patches/Brave-Saga-EN-v0.3.0.xdelta` (0.2.0 now kept only as a patch).

- **English unit and weapon names.** The game's fixed-length string drawer
  (0x8003DAA4, 21 callers) is replaced by a resident routine (0x8000F100) that draws
  ASCII with the proportional Latin font and still draws Japanese pairs. All 144 unit
  names (glossary) and 328 attack/weapon names (`work/translation/en/weapons.json`) are
  written into the EXE's 22-byte fields (`tools/exetext.py`); every name fits its
  132 px field.
- Verified in DuckStation: the whole first chapter (EVENT001: essay, portrait dialogue,
  battle intro) and the first battle map, where the unit window shows "Armed Fighbird".
  The routine itself was also tested on the emulated CPU (`tools/ui_probe.py`).
- New debug tools: `tools/autoplay.py` (advance dialogue until a map/battle; never
  presses during movies), `tools/ui_probe.py`.
- Still Japanese: command menus (Move/Attack/... on the map), tutorial and other menus
  (they go through a different SJIS->glyph converter, see docs/VWF.md), status screen
  labels, item names, the encyclopedia, lab text and ending credits.
- Real hardware: resident block now 0x8000E800..0x8000F400 (see docs/VWF.md).

## 0.2.0 — 2026-12-01 (local test build, not released)

Output: `work/output/Brave Saga (English v0.2.0).bin/.cue`; patch from the original
disc: `work/output/patches/Brave-Saga-EN-v0.2.0.xdelta` (0.1.0 kept only as a patch).

Translation
- **All 8168 event-script messages translated** (91 event files: story, side
  scenarios, battle-event dialogue in EVENTGRP). 100 translation slices of ~80 rows,
  then a three-stage review (accuracy, editorial, proofreading) in 38 units of ~240
  rows; the pilot (EVENT001/051) was reviewed in 0.1.0.
- Every line is checked against the window (3 lines x 276 px); 0 overflows.
- Glossary grown to 296 speakers, 144 units and ~235 terms; gender corrections from
  canon (Gotho, Marder, Butcho, Dino Geist, Jango, Doktor Gauss, the Dagwon seven).
- Consistency passes: identical lines unified (same speaker + same Japanese), echoed
  lines and repeated menu choices matched, corpus-wide normalizations
  (`tools/consistency.py`, `tools/finalize.py`): honorifics dropped, ellipsis length,
  `{F7}` pause spacing, lowercase stutters (names kept), Sharanla's "-shara".

Build
- EVENTGRP.BIN grows from 872 KB to 1057 KB and is relocated to the end of the disc
  image (the game finds files through the ISO directory; verified in game). Largest
  event file +7 KB (EVENT020, 36.5 KB) — well inside the ~685 KB free heap.
- Title credit now reads `github.com/retro-trans v0.2.0`.

Verified in DuckStation: title credit, prologue (EVENT051) end to end. Not verified
in game: the other 90 event files (built and parse-checked only).

Known limits (unchanged)
- Menus, unit/weapon names, battle UI, the encyclopedia (TITLE.BIN *.BD), lab text
  (LABO.BIN LABOTXT.TXT), ending credits (EDSTRING.TXT) and the exe's UI strings are
  still Japanese: they use other renderers (SJIS path) that need their own VWF.
- Unresolved translator/reviewer doubts (ambiguous referents, a few tone calls) are
  kept in the `note` fields of work/translation/en/events/*.json; unverified glossary
  readings (e.g. Hachigashima, Isukui, Shikakku Plateau) are listed in
  work/glossary/README.md.

## 0.1.0 — 2026-12-01 (local test build, not released)

First build. Output: `work/output/Brave Saga (English v0.1.0).bin/.cue`.

Engine / tools
- Disc, archive (`tools/grp.py`) and event-script formats decoded. All 91 EVENTGRP and
  160 BEVTGRP scripts parse cleanly (`tools/evd.py`, `docs/evd_format.md`).
- Text codec for the game's glyph encoding (`tools/bscodec.py`); extraction of all
  8168 event messages to `work/translation/en/events/` (`tools/script.py`).
- Event scripts are rebuilt with relocated text: messages may grow freely; every
  relative jump/pointer is recomputed (byte-identical rebuild when nothing is translated).
- Variable-width font for the dialogue window (`tools/vwf.py`, `docs/VWF.md`): English
  glyphs packed into the game's 16 px sprite cells; resident code copied to kernel RAM
  by a boot stub. Fit checker for the 3-line x 276 px window.
- Title screen credit `github.com/retro-trans v0.1.0` (bottom right, under the
  copyright line) drawn into the title background (`tools/title_credit.py`).
- Debug kit: project DuckStation on GDB port 2361, virtual pad + framebuffer grabs,
  watchpoints, transfer logger, VWF hot reload (`docs/debug_tools.md`).
- Glossary: 296 speakers, 144 units, 117 terms with sources (`work/glossary/`).

Translation
- EVENT051 (prologue, 22 rows) and EVENT001 (opening essay and first chapter,
  148 rows) translated. All other text is still Japanese.

Known limits
- Only the event-dialogue window has English support. Menus, unit/weapon names,
  battle text and the exe's UI strings are untouched (separate renderers, still to do).
- Real-hardware: kernel RAM 0x8000E800-0x8000F100 assumed free (see docs/VWF.md).
