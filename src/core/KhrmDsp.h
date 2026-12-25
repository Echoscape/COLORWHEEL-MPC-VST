// Colorwheel engine - C++ port of the KHRM DSP from klknn/kdr (source/kdr/khrm/dsp.d).
// Original: Copyright klknn, Boost Software License 1.0 (see LICENSE-kdr-BSL-1.0.txt).
// Port and MPC additions (octave shift, per-note level taps, denormal guards): ECHOSCAPE.
//
// What it does: the input feeds a bank of tuned fractional-delay comb filters, one per active pitch class
// (C..B, octave 3 = MIDI 48..59). The Color knob blends dry -> wet (0..100 %) then pushes feedback and
// saturation past 100 % for long, driven resonance. High Quality adds stereo-detuned combs plus an octave
// below and above. Spectral mode high-passes the send, ducks it on transients and adds attack back.
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <vector>

namespace cw {

constexpr float kPi = 3.14159265358979f;

inline float fastTanh (float x)
{
    if (x < -3.0f) return -1.0f;
    if (x > 3.0f) return 1.0f;
    const float x2 = x * x;
    return x * (27.0f + x2) / (27.0f + 9.0f * x2);
}

struct OnePoleHPF
{
    float prevX = 0, prevY = 0, a = 0.995f;
    void reset() { prevX = prevY = 0; }
    void setCutoff (float freq, float sr)
    {
        if (sr <= 0) return;
        const float costh = 2.0f - std::cos (2.0f * kPi * freq / sr);
        a = costh - std::sqrt (costh * costh - 1.0f);
    }
    float apply (float x)
    {
        const float y = a * (prevY + x - prevX);
        prevX = x;
        prevY = std::fabs (y) < 1e-20f ? 0.0f : y;
        return prevY;
    }
};

struct FractionalComb
{
    static constexpr int kSize = 8192, kMask = kSize - 1;
    std::vector<float> buffer = std::vector<float> (kSize, 0.0f);
    int writePtr = 0;
    float feedbackLast = 0;

    void reset() { std::fill (buffer.begin(), buffer.end(), 0.0f); writePtr = 0; feedbackLast = 0; }

    float apply (float x, float delaySamples, float feedback, float damp)
    {
        delaySamples = std::clamp (delaySamples, 2.0f, (float) (kSize - 2));
        const float readPos = (float) writePtr - delaySamples + (float) kSize;
        int i1 = (int) readPos;
        const float frac = readPos - (float) i1;
        i1 &= kMask;
        const int i2 = (i1 + 1) & kMask;
        const float delayed = (1.0f - frac) * buffer[(size_t) i1] + frac * buffer[(size_t) i2];
        feedbackLast = delayed * (1.0f - damp) + feedbackLast * damp;          // HF damping in the loop
        if (std::fabs (feedbackLast) < 1e-20f) feedbackLast = 0;
        const float fb = std::clamp (feedbackLast, -2.0f, 2.0f);              // soft limit, no blow-ups
        buffer[(size_t) writePtr] = x + feedback * fb;
        writePtr = (writePtr + 1) & kMask;
        return delayed;
    }
};

struct TransientDetector
{
    float fastEnv = 0, slowEnv = 0;
    void reset() { fastEnv = slowEnv = 0; }
    float process (float x)        // 0 = smooth .. 1 = strong attack
    {
        const float a = std::fabs (x);
        fastEnv = a > fastEnv ? 0.3f * a + 0.7f * fastEnv : 0.05f * a + 0.95f * fastEnv;
        slowEnv = 0.005f * a + 0.995f * slowEnv;
        if (fastEnv < 1e-20f) fastEnv = 0;
        if (slowEnv < 1e-20f) slowEnv = 0;
        const float diff = fastEnv - slowEnv;
        if (diff <= 0) return 0;
        return std::min (1.0f, diff / (slowEnv + 0.01f));
    }
};

struct Settings
{
    bool power = true;
    float color = 0.85f;          // 0..2
    int quality = 1;              // 0 low latency, 1 high quality
    bool midiMode = false, spectral = true;
    std::array<bool, 12> scale {};
    std::array<bool, 12> midi {};
    int octave = 0;               // MPC addition: shifts the resonator bank, -2..+2 octaves
};

class Engine
{
public:
    void reset (float sampleRate)
    {
        sr = sampleRate > 0 ? sampleRate : 44100.0f;
        for (int ch = 0; ch < 2; ++ch)
        {
            dc[ch].reset(); dc[ch].setCutoff (25.0f, sr);
            hpf[ch].reset(); hpf[ch].setCutoff (90.0f, sr);
            trans[ch].reset();
            for (int i = 0; i < 12; ++i) { low[ch][i].reset(); mid[ch][i].reset(); high[ch][i].reset(); }
        }
        noteEnv.fill (0.0f);
        envRel = std::exp (-1.0f / (0.25f * sr));
    }

    // In-place safe: reads each frame's input before writing that frame's output.
    void process (const float* inL, const float* inR, float* outL, float* outR, int frames, const Settings& s)
    {
        if (! s.power)
        {
            if (outL != inL) std::memmove (outL, inL, sizeof (float) * (size_t) frames);
            if (outR != inR) std::memmove (outR, inR, sizeof (float) * (size_t) frames);
            for (auto& e : noteEnv) e *= 0.5f;
            active.fill (false);
            return;
        }
        // MIDI mode wins while keys are held
        bool hasMidi = false;
        active.fill (false);
        if (s.midiMode) for (int i = 0; i < 12; ++i) if (s.midi[(size_t) i]) { hasMidi = true; active[(size_t) i] = true; }
        if (! hasMidi) active = s.scale;
        int count = 0;
        for (bool a : active) count += a ? 1 : 0;
        const float invCount = 1.0f / std::sqrt ((float) std::max (1, count));

        float dry, wet, feedback, damping = s.spectral ? 0.08f : 0.18f, drive = 1.0f;
        if (s.color <= 1.0f)
        {
            dry = std::cos (s.color * kPi * 0.5f);
            wet = std::sin (s.color * kPi * 0.5f);
            feedback = 0.84f + 0.145f * s.color;
        }
        else
        {
            const float extra = s.color - 1.0f;
            dry = 0; wet = 1;
            feedback = 0.985f + 0.012f * extra;
            drive = 1.0f + 1.8f * extra;
            damping *= 1.0f - 0.4f * extra;
        }
        const bool hq = s.quality == 1;
        const float detL = hq ? std::exp2 (-3.0f / 1200.0f) : 1.0f, detR = hq ? std::exp2 (3.0f / 1200.0f) : 1.0f;
        float dMid[2][12], dLow[2][12], dHigh[2][12];
        for (int n = 0; n < 12; ++n)
        {
            const float base = 440.0f * std::exp2 (((float) n + 48.0f + 12.0f * (float) s.octave - 69.0f) / 12.0f);
            for (int ch = 0; ch < 2; ++ch)
            {
                const float f = base * (ch ? detR : detL);
                dMid[ch][n] = sr / f;
                dLow[ch][n] = std::min (8190.0f, sr / (f * 0.5f));
                dHigh[ch][n] = sr / (f * 2.0f);
            }
        }
        float frameNote[12];
        for (int f = 0; f < frames; ++f)
        {
            float x[2] = { dc[0].apply (inL[f]), dc[1].apply (inR[f]) };
            float tr[2] = { trans[0].process (x[0]), trans[1].process (x[1]) };
            float send[2] = { x[0], x[1] };
            if (s.spectral)
                for (int ch = 0; ch < 2; ++ch) send[ch] = hpf[ch].apply (send[ch]) * (1.0f - 0.45f * tr[ch]);
            float res[2] = { 0, 0 };
            for (int n = 0; n < 12; ++n)
            {
                if (! active[(size_t) n]) continue;
                float nl = 0;
                for (int ch = 0; ch < 2; ++ch)
                {
                    float v = mid[ch][n].apply (send[ch], dMid[ch][n], feedback, damping);
                    if (hq)
                    {
                        v += 0.65f * low[ch][n].apply (send[ch], dLow[ch][n], feedback * 0.98f, damping * 1.5f);
                        v += 0.45f * high[ch][n].apply (send[ch], dHigh[ch][n], feedback, damping * 0.8f);
                    }
                    res[ch] += v;
                    nl += std::fabs (v);
                }
                frameNote[n] = nl;
            }
            for (int ch = 0; ch < 2; ++ch)
            {
                res[ch] *= invCount;
                if (drive > 1.001f) res[ch] = fastTanh (res[ch] * drive);
                if (s.spectral) res[ch] += 0.25f * tr[ch] * x[ch];
            }
            outL[f] = dry * x[0] + wet * res[0];
            outR[f] = dry * x[1] + wet * res[1];
            for (int n = 0; n < 12; ++n)
            {
                const float a = active[(size_t) n] ? frameNote[n] * 0.5f * invCount * wet : 0.0f;
                noteEnv[(size_t) n] = a > noteEnv[(size_t) n] ? a : noteEnv[(size_t) n] * envRel;
            }
        }
        for (auto& e : noteEnv) if (e < 1e-20f) e = 0;
    }

    std::array<float, 12> noteEnv {};     // per-note resonance level (for the visualiser)
    std::array<bool, 12> active {};       // notes resonating in the last block

private:
    float sr = 44100, envRel = 0.9999f;
    OnePoleHPF dc[2], hpf[2];
    TransientDetector trans[2];
    FractionalComb low[2][12], mid[2][12], high[2][12];
};

} // namespace cw
