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

#include <cstring>
#include <memory>
#include <string>
#include <vector>

namespace {

const char* const kNoteNames[12] = { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" };

struct Preset { const char* name; float color; int quality; bool midi, spectral; bool notes[12]; int octave; };
// the six KHRM factory presets, then two ECHOSCAPE additions
const Preset kPresets[] = {
    { "Colour Bass (E Minor)",       0.85f, 1, false, true,  { 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1 }, 0 },
    { "Sparkle Lead (C Major)",      0.95f, 1, false, true,  { 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, 0 },
    { "Melodic Drum (Pentatonic)",   0.60f, 0, false, true,  { 1, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, 0 },
    { "Ethereal Vocal (Dreamy 7th)", 1.15f, 1, false, false, { 1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 1 }, 0 },
    { "Color Growl (Chromatic)",     0.70f, 1, false, true,  { 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 }, 0 },
    { "MIDI Tracked (Dynamic)",      0.90f, 0, true,  true,  { 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1 }, 0 },
    { "Sub Colour (A Minor)",        0.90f, 1, false, true,  { 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0 }, -1 },
    { "Glass Sparkle (F Lydian)",    0.75f, 1, false, true,  { 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1 }, 1 },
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
        if (index == pPreset && ! applying) applyPreset ((int) std::lround (plain));
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo info;
        info.name = "Colorwheel";
        info.vendor = "ECHOSCAPE";
        info.uniqueId = MPC_FOURCC ('E', 'C', 'c', 'w');
        info.version = 1100;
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
        for (int k = 0; k < 12; ++k) set (pNote[k], p.notes[k] ? 1.0f : 0.0f);
        set (pOctave, (float) p.octave);
        set (pPower, 1.0f);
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

    int pPreset, pPower, pColor, pQuality, pMidi, pSpectral, pNote[12], pOctave, pOutput, pLimiter, pScene;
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
