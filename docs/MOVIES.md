# Movie subtitles

The English build inventories all 51 `VBS*.MOV` files. `work/translation/en/movies.en.json`
contains the timed dialogue, lyrics, and title captions. Edit `movies.json` and regenerate the
English copy with `tools/strip_jp.py` for future revisions. A movie with no subtitle cue has a
coverage note. Times are seconds from the first displayed video frame at 15 fps. `kind: lyric`
adds music notes. An optional `position: top` keeps a lyric visible during overlapping dialogue.
Version 0.10.0 has 147 cues across 46 movies, including 103 dialogue cues, 42 lyric cues,
and two title captions.

The font is Arial Bold at 16 pixels for the original 320 × 240 picture. White glyphs have a
black outline and are centered inside a CRT-safe margin. The outline follows each glyph. The PNGs
used during encoding have transparent pixels between the letters and lines. The build checks
measured line width and limits a caption to two lines.

## Skipping a movie

In v0.10.1, press **Start** on controller 1 during a movie. This works on the first viewing.
A Start button already held when playback begins must be released and pressed again.

`tools/movies.py` patches the pad check in the movie VSync callback at `0x80010F44`. The
callback uses the existing new-press bits at `0x800565F0` and sets the game's own stop flag.
The player finishes the current frame and uses its original CD, audio, GPU, and buffer cleanup.
The change fits in one executable sector and adds no runtime memory or hardware calls.

## Build and preview

Use Python with Pillow, a JDK 9 or later, and `jpsxdec.jar` version 2.1 beta. Put the unpacked
jar under `work/build/movies/vendor/` or set `JPSXDEC_JAR` to its full path. The default typeface
comes from the Windows font folder. Set `BRAVE_SUBTITLE_FONT` to an Arial Bold font file if it
is elsewhere. [jPSXdec 2.1 beta](https://github.com/m35/jpsxdec/releases/tag/v2.1)

Run `python tools/movies.py VBS69` to stage one preview under `work/build/movies/rendered/VBS69/`.
Use `ffmpeg -f psxstr -i english.mov -c:v libx264 -c:a aac preview.mp4` in that folder for a
playable preview. `python tools/build.py 0.10.0` inserts the staged frames in the local English
build and records cue, frame, and sector counts in `work/output/build_0.10.0.json`.

The opening song is Naoko Shirakami's “Awakened Courage” in VBS69. “Let's Go, Might Gaine!”
and “Great Dash!!” are the insert songs in VBS22 and VBS31. The cues follow the edits heard on
the disc. The recording credits and reference spellings were checked against
[Uta-Net](https://www.uta-net.com/song/28561/),
[Sunrise's Might Gaine site](https://www.mightgaine.net/news/?id=19294),
and the JOYSOUND entries for [“Let's Go, Might Gaine!”](https://www.joysound.com/web/search/song/64156)
and [“Great Dash!!”](https://www.joysound.com/web/search/song/64157).

## Translation review

The dialogue review compared raw and isolated audio transcripts with the animation, nearby event
lines, glossary spellings, and named calls from the original series. It checked 22 early movies
(84 raw, 29 voice-activity, and 37 targeted-window transcript rows) and 28 later movies
(66 raw, 29 voice-activity, and 123 targeted-window rows). The opening theme and the two insert
songs were reviewed separately against the disc versions and credited recordings. The editorial
pass kept short command calls and reused the project's existing introductions for Might Gaine
and Might Kaiser. Proofreading checked punctuation, cue order, overlap, and measured width.

- VBS20's name call spans two fragments amid the transformation effects. The isolated audio and
  the on-screen reveal support “Great Da-Garn GX!”
- VBS27 uses the stock combination call and the on-screen reveal to resolve two effects-heavy
  cues. Their wording and timing are inferred.
- VBS15, VBS19, VBS40, VBS60, and VBS73 have no cues. A possible short call around 29 seconds
  in VBS15 remains unclear in the isolated audio.
- Some lyric boundaries in the insert songs are approximate where sound effects mask the vocals.

## PlayStation hardware boundary

- The movie patch changes Form 1 video sectors in place. Movie file extents, frame numbers,
  chunks per frame, XA audio and interleave, video mode, and end markers retain their retail values.
- The encoder rebuilds only the macroblocks touched by the lettering when they fit at the
  original quantizer. For tighter frames it re-encodes the whole image and increases the quantizer
  as needed. Applying this across the picture avoids shaded squares around the letters.
  Each frame must fit its original chunk count and each movie's maximum retail MDEC command size.
- The disc builder regenerates each changed sector's Mode 2 header, EDC, and ECC. Playback uses the
  game's own STRv2 streaming and decode path. Encoding the subtitle changes the VLC workload within
  those retail bounds. Physical-console playback still needs verification.

## Verification

Version 0.10.0 decoded 28,427 frames across all 51 movies. All 45,627 changed movie sectors
passed the EDC and ECC check. The XA sectors and movie extents matched the retail disc byte
for byte. DuckStation played VBS61 at 1× and VBS22 at 2× through the game's movie player. Both
returned normally. The screenshots in `work/ui/movies/` show the decoded 320 × 240 picture and
the `github.com/retro-trans v0.10.0` credit on the title screen. Applying the Xdelta patch to
the retail image reproduced the test image's SHA-256.

For v0.10.1, DuckStation reached native cleanup and returned normally after Start on the first
viewing of VBS61 at 1× and VBS22 at 2×. An already-held Start and a Circle press let playback
continue. VBS74 then played to the end, and the title screen showed the v0.10.1 credit. The patched
image differs from v0.10.0 in one executable sector and two title texture sectors. The retail
Xdelta patch reproduced the v0.10.1 image's SHA-256.

A separate cold boot skipped VBS74 and returned through the original title screen caller.
