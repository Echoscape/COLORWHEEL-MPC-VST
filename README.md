# Colorwheel by ECHOSCAPE

Colorwheel: harmonic resonator and colour sweetener. Tunes any sound to the notes of your key (or the notes you play over MIDI) with 12 tuned comb resonators per octave. Port of KHRM by klknn (Boost License 1.0).

![Colorwheel](previews/Colorwheel_PERFORM.png)

| | |
|---|---|
| ![MAIN](previews/Colorwheel_MAIN.png) | ![NOTES](previews/Colorwheel_NOTES.png) |
| ![SCENES](previews/Colorwheel_SCENES.png) |   |

## Downloads (version 1.0.0)

- [`ECHOSCAPE-Colorwheel-v1.0.0-MPC-Gen1.zip`](dist/ECHOSCAPE-Colorwheel-v1.0.0-MPC-Gen1.zip): MPC Live, Live II, One, One+, X, X SE, Key 61/37, Force (32-bit)
- [`ECHOSCAPE-Colorwheel-v1.0.0-MPC-Gen2.zip`](dist/ECHOSCAPE-Colorwheel-v1.0.0-MPC-Gen2.zip): MPC Live III, MPC XL and later (64-bit); effects also load on the MPC Sample
- [`ECHOSCAPE-Colorwheel-v1.0.0-Windows-CLAP.zip`](dist/ECHOSCAPE-Colorwheel-v1.0.0-Windows-CLAP.zip): Windows 64-bit CLAP
- [`ECHOSCAPE-Colorwheel-v1.0.0-Windows-VST3.zip`](dist/ECHOSCAPE-Colorwheel-v1.0.0-Windows-VST3.zip): Windows 64-bit VST3

The same zips can be attached to a GitHub release.

## Install on the MPC

Needs MPC OS 3.10.1 or later with External Plugin Support turned on:
Preferences > Enhancements (Beta) > Enable Enhancements and External Plugin Support.

  1. Unzip.
  2. Copy the folder "ECHOSCAPE - VST - Colorwheel" into a folder named "VST2 Plugins"
     at the top of your MPC's drive (internal drive, SD card or USB stick). Create the folder if needed.
  3. Restart the MPC, then load Colorwheel as an insert effect.

Each zip also has an INSTALL.txt.

## Source

Full MPC Plugin SDK project: `src/` (engine and plugin), `skin/` (skin builder), `skins/` (built skin), `ui.json`, `plugin.json`, plus the original notes in `PLUGIN-NOTES.md`. Build with `python3 tools/build.py "plugins/Colorwheel" --target all` from the SDK.

*Screens above are rendered with the MPC Plugin SDK previewer; XY pads and live meters are drawn by the MPC itself.*

---
ECHOSCAPE · [thumpermusic.us](https://www.thumpermusic.us) · [Bandcamp](https://thumper1.bandcamp.com/) · [Ko-fi](https://ko-fi.com/jamiestarrmusic)
