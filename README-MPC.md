# COLORWHEEL for the MPC (standalone) by ECHOSCAPE

Colorwheel is a harmonic resonator and colour sweetener. It is a C++ port of **KHRM** by klknn (github.com/klknn/kdr), used under the Boost Software License 1.0; the licence is in `LICENSE-kdr-BSL-1.0.txt`.

## How it works

* You light the notes of your key on the 12-note keyboard (C to B).
* Each lit note gets a tuned comb resonator, so the input rings at those pitches. This works on drums, bass, vocals, pads and anything else.
* **Color** sets how much of that you hear:
  * **0–100 %:** blends from dry to fully resonant.
  * **100–200 %:** fully wet, with the feedback pushed toward endless ringing and harmonic saturation added. This is the colour-bass growl range.
* **Quality:**
  * **Low Latency:** one resonator per note.
  * **High Quality:** stereo-detuned resonators plus an octave below and an octave above each note.
* **Spectral:** cuts the low mud from what feeds the resonators, ducks it on transients and adds the attack back, so hits stay punchy.
* **MIDI:** while you hold notes on the track's MIDI, those notes replace the keyboard selection. When you let go, it goes back to the keyboard.

### MPC additions (not in KHRM)

* **Octave:** shifts the resonators from −2 to +2 octaves. 0 is the original tuning (C3–B3).
* **Output:** an output level control.
* **Limiter:** on by default. Long high-Color tails can get loud, and the limiter keeps the output from clipping.

## Presets

* The six KHRM presets: Colour Bass (E Minor), Sparkle Lead (C Major), Melodic Drum (Pentatonic), Ethereal Vocal (Dreamy 7th), Color Growl (Chromatic) and MIDI Tracked (Dynamic).
* Two new ones: Sub Colour (A Minor, one octave down) and Glass Sparkle (F Lydian, one octave up).

## MIDI mode on the MPC

1. Load Colorwheel as an insert effect on the track you want to colour.
2. Turn on **MIDI**.
3. Send it notes, for example from a MIDI track whose output is routed to that track.

## Build

From the SDK folder:

```
python tools/build.py plugins/colorwheel
```

Copy the `ECHOSCAPE - VST - Colorwheel` folder it creates into `VST2 Plugins` on the MPC drive.

## Touch screen (F1 PERFORM)

* **The wheel:** 12 note discs sit around a colour wheel. Tap a disc to light that note.
  * Each disc glows as its resonator rings.
  * The small dot inside the ring shows which notes are sounding now, including notes held in MIDI mode.
* **COLOR knob:** sits in the centre of the wheel. Its arc runs hot past 100 %.
* **Switches:** POWER, HQ (Quality), SPECTRAL, MIDI and LIMIT.
* **Knobs:** OCTAVE and OUTPUT.
* **Meters:** an output spectrum, plus IN and OUT meters.
* **SCENE:** tap a thumbnail to change the backdrop. The 8 scenes run from intergalactic anime to street pop art: Cosmic Orb, Dusk Highway, Gold Shore, Blue Ridge, Wheat Field, Pencil Pop, Crimson Tree and Wisteria Riot.
  * All of the artwork is original and drawn by `skin/build_skins.py`.
  * The scene changes only the look, not the sound, and it is saved with the project.
* **Q-Links:**
  * Q1 Color, Q2 Octave, Q3 Output, Q4 Preset, Q5 Scene
  * Q6 Quality, Q7 Spectral, Q8 MIDI
  * Q9–Q15 the white keys (C D E F G A B)
  * Q16 Power

**Other pages:** F2 MAIN (all controls) and F3 NOTES (the 12 note switches plus Octave and MIDI).
