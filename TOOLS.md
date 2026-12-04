# Brave Saga tools

Run the commands from the repository root with Python 3.11 or newer. Install
the Python dependencies with `python -m pip install -r requirements.txt`.
Disc tools expect the Japanese SLPS-01756 image in raw 2352-byte sector format.

| Tools | Purpose |
| --- | --- |
| `extract_iso.py`, `build_disc.py`, `cdsector.py` | Extract disc files and write updated ISO9660 records and Mode 2 sectors |
| `grp.py`, `bslz.py` | Unpack and rebuild game archives and compressed graphics |
| `evd.py`, `bscodec.py`, `script.py`, `strip_jp.py` | Inspect event programs, decode text, rebuild messages and export English-only working copies |
| `slice.py`, `chunks.py`, `rvmerge.py`, `consistency.py`, `finalize.py`, `term.py` | Coordinate and review translation edits with local working files and a glossary |
| `build.py`, `vwf.py`, `fontstyle.py`, `title_credit.py`, `battleskip.py` | Assemble test images and install the shared renderer and title credit |
| `tim.py`, `font12.py`, `plates.py`, `glyphlabels.py`, `titlecards.py`, `victorycards.py` | Inspect and rebuild native graphics |
| `exetext.py`, `labexe.py`, `labstatus.py`, `levelup.py`, `menutext.py`, `terrain.py`, `save_menu.py` | Patch menu and status text from local translation data |
| `opening.py`, `movies.py`, `MovieOverlay.java` | Prepare opening graphics and captions and insert movie subtitles from local assets |
| `mips.py`, `masm.py`, `find_sjis.py`, `gdb*.py`, `dsstate.py`, `emu.ps1` | Disassembly, assembly, and local DuckStation debugging |
| `vcdiff.py` | Create and apply the tool's uncompressed VCDIFF format. Use xdelta3 for the published patch. |

[Translation walkthrough](TRANSLATING.md) · [DuckStation debugger](docs/debug_tools.md) · [Native menu formats](docs/MENUS.md) · [Movie pipeline](docs/MOVIES.md)

`build.py VERSION --dialogue-only` uses the disc and locally edited event JSON.
The complete development build also needs the local translation tables, opening
artwork, staged FMVs, and the movie-tool dependencies described in the movie notes.
Debugger and trace tools use a separate local DuckStation installation and BIOS.
