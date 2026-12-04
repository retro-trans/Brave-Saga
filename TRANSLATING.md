# Extract, edit, and rebuild dialogue

Use your own dump of the original Japanese disc, **SLPS-01756**. Extract a CHD
to a raw Mode 2 BIN first. Run these commands from the repository root.

## Extract the script

Place the source image in the repository root as
`Shin Sedai Robot Senki - Brave Saga (Japan).bin`.

```sh
python -m pip install -r requirements.txt
python tools/extract_iso.py "Shin Sedai Robot Senki - Brave Saga (Japan).bin" work/source/disc
python tools/grp.py x work/source/disc/EVENTGRP.BIN work/source/grp/EVENTGRP
python tools/grp.py x work/source/disc/TITLE.BIN work/source/grp/TITLE
python tools/script.py extract
```

The extractor writes one file per event under `work/translation/en/events/`.
Each row has a stable ID, a speaker, the source in `ja`, and an editable `en`
field. An empty `en` field keeps the original line. Re-extraction preserves edits
in the local working files by row ID.

## Edit and validate

Keep row IDs and control codes such as `{F7}` and `{F8}` intact. Use `\n` for
line breaks. The window fits three text lines of up to 276 pixels each. A row
flagged `head` uses its first line in the speaker slot. `script.py fit` checks
the actual glyph widths.

```sh
python tools/script.py fit
python tools/build.py 0.1.0 --dialogue-only
```

Open `work/output/Brave Saga (English v0.1.0).cue` in your emulator. The build
uses the current shared renderer and records event changes and text-fit problems
in `work/output/build_0.1.0.json`. Boot fresh when checking edits.

To share an edit, run `python tools/strip_jp.py` and review the resulting
`.en.json` copy. Keep the disc dump, extracted Japanese text, and original
working JSON on your machine.

[Tool reference](TOOLS.md) · [Event-script format](docs/evd_format.md)
