# Brave Saga — English translation

An unofficial English translation of **Shin Sedai Robot Senki: Brave Saga** for
PlayStation. The patch applies to the original Japanese disc (**SLPS-01756**).

## Contribute

Bug reports, proofreading and playtesting are welcome. For an in-game issue,
include the episode or screen, your patch version, and a screenshot if you have
one. [GitHub Issues](https://github.com/retro-trans/Brave-Saga/issues) ·
[Retro Trans Discord](https://discord.gg/MssepShjmB)

## Play it

Download **[v0.8.0](https://github.com/retro-trans/Brave-Saga/releases/tag/v0.8.0)**.
It includes English story and side-scenario dialogue, tutorial and lab text,
unit and weapon names, and several battle menus and results windows.
Opening text, movie subtitles, episode and victory cards, and the encyclopedia
remain in Japanese in this release.

### Apply

In [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest),
open **Automatic**, click **Refresh catalog**, and select your original Japanese
BIN. Choose **Latest** to install v0.8.0. Keep the original CUE beside its BIN
so the app can produce a matching CUE for the English image.

For manual patching, use [DeltaPatcher](https://github.com/marco-calautti/DeltaPatcher)
or xdelta3. If you have a CHD, extract the raw BIN first.

| Your source image | Patch |
| --- | --- |
| Original Japanese SLPS-01756 disc, raw 2352-byte sector BIN | `Brave-Saga-EN-v0.8.0.xdelta` |

```sh
xdelta3 -d -s "Shin Sedai Robot Senki - Brave Saga (Japan).bin" Brave-Saga-EN-v0.8.0.xdelta "Brave Saga (English v0.8.0).bin"
```

When applying the patch manually, copy the original CUE and update its `FILE`
line to point to the patched BIN. Open the English CUE, start from a fresh boot,
and load an in-game memory-card save. Emulator save states can retain the old
executable and graphics. The release includes SHA-256 checksums for the source,
output, and patch.

## Translate it

Use a dump of your own Japanese disc to extract the event script, edit text, and
build a local test image. [Translation workflow](TRANSLATING.md) · [Tool reference](TOOLS.md)

The tools on `main` follow active development. For the published v0.8.0 build,
use the Xdelta asset from its release.

## What is here

| Path | Contents |
| --- | --- |
| [Releases](https://github.com/retro-trans/Brave-Saga/releases) | Xdelta downloads, installation notes, and validation details |
| [Release history](docs/RELEASES.md) | Changes and coverage by public release |
| [Changelog](CHANGELOG.md) | Development build and tool changes |
| [`tools/`](tools/) | Disc and archive utilities, script tools, renderers, and DuckStation debugging |
| [Event-script format](docs/evd_format.md) | Message layout, instructions, and pointer handling |
| [Engine notes](docs/VWF.md) | Variable-width font and real-hardware assumptions |
| [Font notice](docs/fusion-pixel-font-license.md) | Fusion Pixel Font credit and SIL Open Font License |

## Do not sell this

The patch is free. Please keep pre-patched discs and downloads out of paid listings.

## Credits

Retro Trans used language models for the English draft and reviewed it for
accuracy, dialogue, and text fit. The title credit uses the proportional Latin
strike from [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font) by
TakWolf and contributors.
