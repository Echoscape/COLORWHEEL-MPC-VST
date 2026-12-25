# Colorwheel by ECHOSCAPE

Colorwheel: harmonic resonator and colour sweetener. Tunes any sound to the notes of your key (or the notes you play over MIDI) with 12 tuned comb resonators per octave. Port of KHRM by klknn (Boost License 1.0).

![Colorwheel](previews/Colorwheel_PERFORM.png)

| | |
|---|---|
| ![MAIN](previews/Colorwheel_MAIN.png) | ![NOTES](previews/Colorwheel_NOTES.png) |

## Downloads (version 1.2.0)

- [`ECHOSCAPE-Colorwheel-v1.2.0-MPC-Gen1.zip`](dist/ECHOSCAPE-Colorwheel-v1.2.0-MPC-Gen1.zip): MPC Live, Live II, One, One+, X, X SE, Key 61/37, Force (32-bit)
- [`ECHOSCAPE-Colorwheel-v1.2.0-MPC-Gen2.zip`](dist/ECHOSCAPE-Colorwheel-v1.2.0-MPC-Gen2.zip): MPC Live III, MPC XL and later (64-bit); effects also load on the MPC Sample

The same zips can be attached to a GitHub release.


## Key + Scale selector (new in 1.2)

Pick a **Key** and a **Scale** and the wheel lights the right notes. There are 33 scales, modes and chords: Major, the minors, every mode, pentatonics, Blues, Phrygian Dominant, Hungarian Minor, Double Harmonic, Hirajoshi, In Sen, Whole Tone, Diminished, Chromatic, plus chord shapes (triads, sus, power 5th, 7ths, 9ths, Minor 11th, Dreamy Maj7#11). Tap a note by hand and the scale switches to **Custom**. On PERFORM, tap a selector and turn the data wheel, or double-tap it for the full list (Q6 = Key, Q7 = Scale).

New presets that use the selector: Hyperpop Shine (D Lydian), Slushwave Haze (A Dorian), PlugnB Glow (F# Min9), K-Pop Bright (B Maj Pent), Chiptune Arp (C Triad), Future R&B (Eb Maj9), Dark Trap (C Phryg Dom), Koto Dream (A Hirajoshi), Dreamy Keys (G Maj7#11).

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
