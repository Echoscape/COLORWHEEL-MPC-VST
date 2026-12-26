// COLORWHEEL for the MPC (standalone) by ECHOSCAPE - harmonic resonator / colour sweetener effect.
// Port of KHRM from klknn/kdr (Boost Software License 1.0, see LICENSE-kdr-BSL-1.0.txt).
//
// Pick the notes of your key on the 12-note keyboard (or play them in MIDI mode) and Color tunes the
// input to them: 0-100 % blends in the resonators, 100-200 % pushes feedback and saturation for long,
// driven colour-bass tails. MPC additions: Octave, Mix trim (Output), a safety limiter, real meters and
// per-note resonance lights.

#include "mpc_plugin.h"
#include "core/KhrmDsp.h"
#include "Vis.h"

#include <algorithm>
#include <array>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

namespace {

const char* const kNoteNames[12] = { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" };

// Scale selector: "Custom" keeps whatever notes are lit; every other entry lights its notes from the Key.
struct Scale { const char* name; int steps[12]; int count; };
const Scale kScales[] = {
    { "Custom",            {}, 0 },
    { "Major",             { 0, 2, 4, 5, 7, 9, 11 }, 7 },
    { "Natural Minor",     { 0, 2, 3, 5, 7, 8, 10 }, 7 },
    { "Harmonic Minor",    { 0, 2, 3, 5, 7, 8, 11 }, 7 },
    { "Melodic Minor",     { 0, 2, 3, 5, 7, 9, 11 }, 7 },
    { "Dorian",            { 0, 2, 3, 5, 7, 9, 10 }, 7 },
    { "Phrygian",          { 0, 1, 3, 5, 7, 8, 10 }, 7 },
    { "Lydian",            { 0, 2, 4, 6, 7, 9, 11 }, 7 },
    { "Mixolydian",        { 0, 2, 4, 5, 7, 9, 10 }, 7 },
    { "Locrian",           { 0, 1, 3, 5, 6, 8, 10 }, 7 },
    { "Major Pentatonic",  { 0, 2, 4, 7, 9 }, 5 },
    { "Minor Pentatonic",  { 0, 3, 5, 7, 10 }, 5 },
    { "Blues",             { 0, 3, 5, 6, 7, 10 }, 6 },
    { "Phrygian Dominant", { 0, 1, 4, 5, 7, 8, 10 }, 7 },
    { "Hungarian Minor",   { 0, 2, 3, 6, 7, 8, 11 }, 7 },
    { "Double Harmonic",   { 0, 1, 4, 5, 7, 8, 11 }, 7 },
    { "Hirajoshi",         { 0, 2, 3, 7, 8 }, 5 },
    { "In Sen",            { 0, 1, 5, 7, 10 }, 5 },
    { "Whole Tone",        { 0, 2, 4, 6, 8, 10 }, 6 },
    { "Diminished",        { 0, 2, 3, 5, 6, 8, 9, 11 }, 8 },
    { "Chromatic",         { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 }, 12 },
    { "Major Triad",       { 0, 4, 7 }, 3 },
    { "Minor Triad",       { 0, 3, 7 }, 3 },
    { "Sus2",              { 0, 2, 7 }, 3 },
    { "Sus4",              { 0, 5, 7 }, 3 },
    { "Power (5th)",       { 0, 7 }, 2 },
    { "Major 7th",         { 0, 4, 7, 11 }, 4 },
    { "Minor 7th",         { 0, 3, 7, 10 }, 4 },
    { "Dominant 7th",      { 0, 4, 7, 10 }, 4 },
    { "Add9",              { 0, 2, 4, 7 }, 4 },
    { "Major 9th",         { 0, 2, 4, 7, 11 }, 5 },
    { "Minor 9th",         { 0, 2, 3, 7, 10 }, 5 },
    { "Minor 11th",        { 0, 2, 3, 5, 7, 10 }, 6 },
    { "Dreamy Maj7#11",    { 0, 4, 6, 7, 11 }, 5 },
};
constexpr int kNumScales = (int) (sizeof (kScales) / sizeof (kScales[0]));

std::array<bool, 12> scaleNotes (int scale, int key)
{
    std::array<bool, 12> n {};
    const Scale& sc = kScales[std::clamp (scale, 1, kNumScales - 1)];
    for (int k = 0; k < sc.count; ++k) n[(size_t) ((sc.steps[k] + key) % 12)] = true;
    return n;
}

struct Preset { const char* name; float color; int quality; bool midi, spectral; bool notes[12]; int octave;
                int key = -1, scale = -1; };   // key/scale >= 0: the notes come from the scale selector
// the six KHRM factory presets, two ECHOSCAPE additions, then scale-selector presets
const Preset kPresets[] = {
    { "Colour Bass (E Minor)",       0.85f, 1, false, true,  { 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1 }, 0 , 4, 11 },
    { "Sparkle Lead (C Major)",      0.95f, 1, false, true,  { 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, 0 , 0, 10 },
    { "Melodic Drum (Pentatonic)",   0.60f, 0, false, true,  { 1, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, 0 },
    { "Ethereal Vocal (Dreamy 7th)", 1.15f, 1, false, false, { 1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 1 }, 0 },
    { "Color Growl (Chromatic)",     0.70f, 1, false, true,  { 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 }, 0 , 0, 20 },
    { "MIDI Tracked (Dynamic)",      0.90f, 0, true,  true,  { 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1 }, 0 , 4, 11 },
    { "Sub Colour (A Minor)",        0.90f, 1, false, true,  { 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, -1 , 9, 11 },
    { "Glass Sparkle (F Lydian)",    0.75f, 1, false, true,  { 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1 }, 1 , 5, 7 },
    { "Hyperpop Shine (D Lydian)",   1.00f, 1, false, true,  {}, 1,  2, 7 },
    { "Slushwave Haze (A Dorian)",   1.25f, 1, false, false, {}, 0,  9, 5 },
    { "PlugnB Glow (F# Min9)",       0.90f, 1, false, true,  {}, 0,  6, 31 },
    { "K-Pop Bright (B Maj Pent)",   0.80f, 1, false, true,  {}, 0, 11, 10 },
    { "Chiptune Arp (C Triad)",      0.70f, 0, false, true,  {}, 1,  0, 21 },
    { "Future R&B (Eb Maj9)",        1.05f, 1, false, false, {}, 0,  3, 30 },
    { "Dark Trap (C Phryg Dom)",     0.95f, 1, false, true,  {}, -1, 0, 13 },
    { "Koto Dream (A Hirajoshi)",    0.85f, 1, false, true,  {}, 0,  9, 16 },
    { "Dreamy Keys (G Maj7#11)",     1.10f, 1, false, false, {}, 0,  7, 33 },
};
constexpr int kNumPresets = (int) (sizeof (kPresets) / sizeof (kPresets[0]));

} // namespace

class Colorwheel : public mpc::Plugin
{
public:
    Colorwheel() : mpc::Plugin (makeInfo())
    {
        std::vector<std::string> names;
        for (const auto& p : kPresets) names.push_back (p.name);
        pPreset = addParam (mpc::choiceParam ("preset", "Preset", names, 0));     // first: restored first
        pPower = addParam (mpc::boolParam ("power", "Power", true));
        pColor = addParam (mpc::floatParam ("color", "Color", 0, 200, 85, "%", 0));
        pQuality = addParam (mpc::choiceParam ("quality", "Quality", { "Low Latency", "High Quality" }, 1));
        pMidi = addParam (mpc::boolParam ("midi", "MIDI", false));
        pSpectral = addParam (mpc::boolParam ("spectral", "Spectral", true));
        for (int i = 0; i < 12; ++i)
            pNote[i] = addParam (mpc::boolParam (keep (std::string ("note_") + std::to_string (i)), kNoteNames[i], kPresets[0].notes[i]));
        pOctave = addParam (mpc::intParam ("octave", "Octave", -2, 2, 0));
        pOutput = addParam (mpc::floatParam ("output", "Output", -24, 12, 0, "dB", 1));
        pLimiter = addParam (mpc::boolParam ("limiter", "Limiter", true));
        {   // the PERFORM screen's backdrop, from intergalactic anime to street pop art (UI only)
            auto sc = mpc::choiceParam ("scene", "Scene", { "Cosmic Orb", "Dusk Highway", "Gold Shore", "Blue Ridge", "Wheat Field",
                                                           "Pencil Pop", "Crimson Tree", "Wisteria Riot",
                                                           "Synthwave CRT", "Psychedelic Eye" }, 8);
            sc.automatable = false;
            pScene = addParam (sc);
        }
        {
            std::vector<std::string> sn;
            for (const auto& sc : kScales) sn.push_back (sc.name);
            pScale = addParam (mpc::choiceParam ("scale", "Scale", sn, 0));
        }
        // Key after Scale: a state load restores the scale first, then the key re-lights its notes
        pKey = addParam (mpc::choiceParam ("key", "Key", { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" }, 4));
        // visuals (display only)
        auto vis = [&] (const std::string& id, const std::string& name, int steps)
        {
            std::vector<std::string> v; for (int i = 0; i < steps; ++i) v.push_back (std::to_string (i));
            auto p = mpc::choiceParam (keep (id), keep (name), v, 0); p.automatable = false; return addParam (p);
        };
        pVisNote = vis ("vis_note_1", "Vis Note 1", 16);
        for (int i = 1; i < 12; ++i) vis ("vis_note_" + std::to_string (i + 1), "Vis Note " + std::to_string (i + 1), 16);
        pVisLit = vis ("vis_lit_1", "Vis Lit 1", 3);
        for (int i = 1; i < 12; ++i) vis ("vis_lit_" + std::to_string (i + 1), "Vis Lit " + std::to_string (i + 1), 3);
        pVisIn = vis ("vis_in", "Vis In", 16);
        pVisOut = vis ("vis_out", "Vis Out", 16);
        pVisSpec = vis ("vis_spec_1", "Vis Spec 1", 12);
        for (int b = 1; b < vis::Spectrum::kBands; ++b) vis ("vis_spec_" + std::to_string (b + 1), "Vis Spec " + std::to_string (b + 1), 12);
        for (int& v : lastVis) v = -1;

        for (int i = 0; i < kNumPresets; ++i)
        {
            applyPreset (i);
            std::vector<float> v;
            for (int k = 0; k < numParams(); ++k) v.push_back (get (k));
            addProgram (kPresets[i].name, v);
        }
        applyPreset (0);
    }

    void prepare (double sampleRate, int) override
    {
        sr = sampleRate;
        dsp.reset ((float) sr);
        limiter.prepare (sr);
        mIn[0].prepare (sr); mIn[1].prepare (sr); mOut[0].prepare (sr); mOut[1].prepare (sr);
        spec.prepare (sr); clock.prepare (sr);
    }
    void reset() override { dsp.reset ((float) sr); midiHeld.fill (0); clock.holdFor (sr, 2.0); }

    void process (mpc::ProcessContext& ctx) override
    {
        if (ctx.numOutputs < 2) return;
        const int n = ctx.numFrames;
        float* L = ctx.outputs[0];
        float* R = ctx.outputs[1];
        const float* inL = (ctx.inputs && ctx.numInputs > 0 && ctx.inputs[0]) ? ctx.inputs[0] : L;
        const float* inR = (ctx.inputs && ctx.numInputs > 1 && ctx.inputs[1]) ? ctx.inputs[1] : inL;

        cw::Settings s;
        s.power = getBool (pPower);
        s.color = get (pColor) / 100.0f;
        s.quality = getInt (pQuality);
        s.midiMode = getBool (pMidi);
        s.spectral = getBool (pSpectral);
        s.octave = getInt (pOctave);
        for (int i = 0; i < 12; ++i) s.scale[(size_t) i] = getBool (pNote[i]);

        // meter the input before it is overwritten (buffers are usually shared)
        for (int i = 0; i < n; ++i) { mIn[0].push (inL[i]); mIn[1].push (inR[i]); }

        // split the block at MIDI events so held notes switch exactly where they happen
        int pos = 0;
        auto run = [&] (int upto)
        {
            if (upto <= pos) return;
            for (int i = 0; i < 12; ++i) s.midi[(size_t) i] = midiHeld[(size_t) i] > 0;
            dsp.process (inL + pos, inR + pos, L + pos, R + pos, upto - pos, s);
            pos = upto;
        };
        for (int e = 0; e < ctx.numMidiEvents; ++e)
        {
            const auto& ev = ctx.midi[e];
            run (std::clamp (ev.sampleOffset, 0, n));
            if (ev.isNoteOn()) ++midiHeld[(size_t) (ev.note() % 12)];
            else if (ev.isNoteOff()) { auto& h = midiHeld[(size_t) (ev.note() % 12)]; h = std::max (0, h - 1); }
            else if (ev.isAllNotesOff()) midiHeld.fill (0);
        }
        run (n);

        const float outG = std::pow (10.0f, get (pOutput) / 20.0f);
        const bool lim = getBool (pLimiter);
        limiter.set (-0.5, 0.0);
        for (int i = 0; i < n; ++i)
        {
            float l = L[i] * outG, r = R[i] * outG;
            if (lim) limiter.process (l, r);
            if (! std::isfinite (l) || ! std::isfinite (r)) l = r = 0;
            L[i] = l; R[i] = r;
            mOut[0].push (l); mOut[1].push (r); spec.push (l, r);
        }
        if (clock.tick (n)) updateVisuals();
    }

    void parameterChanged (int index, float plain) override
    {
        if (applying) return;
        if (index == pPreset) applyPreset ((int) std::lround (plain));
        else if (index == pScale || index == pKey) applyScale();
        else if (index >= pNote[0] && index <= pNote[11] && getInt (pScale) != 0 && ! matchesScale (getInt (pScale), getInt (pKey)))
        {   // a note was changed by hand: the scale is now custom
            applying = true; set (pScale, 0.0f); applying = false;
        }
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo info;
        info.name = "Colorwheel";
        info.vendor = "ECHOSCAPE";
        info.uniqueId = MPC_FOURCC ('E', 'C', 'c', 'w');
        info.version = 1200;
        info.isInstrument = false;
        info.numInputs = 2;
        info.numOutputs = 2;
        info.wantsMidi = true;
        info.tailSamples = 44100 * 4;
        return info;
    }
    std::vector<std::unique_ptr<std::string>> strings;
    const char* keep (const std::string& s) { strings.push_back (std::make_unique<std::string> (s)); return strings.back()->c_str(); }

    void applyPreset (int i)
    {
        i = std::clamp (i, 0, kNumPresets - 1);
        const Preset& p = kPresets[i];
        applying = true;
        set (pPreset, (float) i);
        set (pColor, p.color * 100.0f);
        set (pQuality, (float) p.quality);
        set (pMidi, p.midi ? 1.0f : 0.0f);
        set (pSpectral, p.spectral ? 1.0f : 0.0f);
        std::array<bool, 12> notes {};
        for (int k = 0; k < 12; ++k) notes[(size_t) k] = p.notes[k];
        if (p.scale > 0) notes = scaleNotes (p.scale, p.key);
        for (int k = 0; k < 12; ++k) set (pNote[k], notes[(size_t) k] ? 1.0f : 0.0f);
        set (pOctave, (float) p.octave);
        set (pPower, 1.0f);
        // show the preset's key and scale in the selector (Custom if it isn't a named scale)
        int key = p.key >= 0 ? p.key : 0, scale = p.scale > 0 ? p.scale : 0;
        if (scale == 0)
            for (int sc = 1; sc < kNumScales && scale == 0; ++sc)
                for (int r = 0; r < 12; ++r)
                    if (scaleNotes (sc, r) == notes) { scale = sc; key = r; break; }
        set (pKey, (float) key);
        set (pScale, (float) scale);
        applying = false;
    }

    bool matchesScale (int scale, int key)
    {
        const auto n = scaleNotes (scale, key);
        for (int k = 0; k < 12; ++k) if (getBool (pNote[k]) != n[(size_t) k]) return false;
        return true;
    }
    void applyScale()
    {
        const int scale = getInt (pScale);
        if (scale == 0) return;   // Custom: leave the lit notes alone
        const auto n = scaleNotes (scale, getInt (pKey));
        applying = true;
        for (int k = 0; k < 12; ++k) set (pNote[k], n[(size_t) k] ? 1.0f : 0.0f);
        applying = false;
    }

    void show (int index, int value, int k) { if (lastVis[k] != value) { lastVis[k] = value; set (index, (float) value); } }
    void updateVisuals()
    {
        for (int i = 0; i < 12; ++i)
        {
            show (pVisNote + i, vis::level (dsp.noteEnv[(size_t) i], -42.0f, 16), i);
            // 0 off, 1 in the scale, 2 resonating now (MIDI-held or scale note with energy)
            const bool on = dsp.active[(size_t) i];
            show (pVisLit + i, on ? (dsp.noteEnv[(size_t) i] > 0.003f ? 2 : 1) : 0, 12 + i);
        }
        show (pVisIn, vis::level (std::max (mIn[0].env, mIn[1].env), -48.0f, 16), 24);
        show (pVisOut, vis::level (std::max (mOut[0].env, mOut[1].env), -48.0f, 16), 25);
        for (int b = 0; b < vis::Spectrum::kBands; ++b) show (pVisSpec + b, spec.band (b, 12), 26 + b);
        mIn[0].flush(); mIn[1].flush(); mOut[0].flush(); mOut[1].flush(); spec.flush();
    }

    struct Limiter
    {
        float env = 0, thr = 0.94f, outGain = 1, rel = 0.0005f;
        void prepare (double s) { rel = (float) (1.0 - std::exp (-1.0 / (0.08 * s))); env = 0; }
        void set (double thrDb, double outDb) { thr = (float) std::pow (10.0, thrDb / 20.0); outGain = (float) std::pow (10.0, outDb / 20.0); }
        void process (float& l, float& r)
        {
            const float pk = std::max (std::fabs (l), std::fabs (r));
            env = pk > env ? pk : env + (pk - env) * rel;
            if (env < 1e-20f) env = 0;
            const float g = env > thr ? thr / env : 1.0f;
            l *= g * outGain; r *= g * outGain;
        }
    };

    int pPreset, pKey, pScale, pPower, pColor, pQuality, pMidi, pSpectral, pNote[12], pOctave, pOutput, pLimiter, pScene;
    int pVisNote, pVisLit, pVisIn, pVisOut, pVisSpec;
    cw::Engine dsp;
    Limiter limiter;
    double sr = 44100;
    bool applying = false;
    std::array<int, 12> midiHeld {};
    vis::Meter mIn[2], mOut[2];
    vis::Spectrum spec;
    vis::Clock clock;
    int lastVis[40];
};

MPC_PLUGIN_ENTRY (Colorwheel)
