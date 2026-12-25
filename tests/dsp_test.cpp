// Offline test: noise bursts and a saw bass through the resonator; writes WAVs, checks stability and timing.
#include "../src/core/KhrmDsp.h"
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <random>
static void wav (const char* path, const std::vector<float>& L, const std::vector<float>& R, int sr)
{
    FILE* f = std::fopen (path, "wb"); if (! f) return;
    const uint32_t n = (uint32_t) L.size(), data = n * 4, riff = 36 + data, br = sr * 4, fl = 16; const uint16_t ch = 2, bits = 16, fmt = 1, ba = 4;
    std::fwrite ("RIFF", 1, 4, f); std::fwrite (&riff, 4, 1, f); std::fwrite ("WAVEfmt ", 1, 8, f); std::fwrite (&fl, 4, 1, f); std::fwrite (&fmt, 2, 1, f);
    std::fwrite (&ch, 2, 1, f); std::fwrite (&sr, 4, 1, f); std::fwrite (&br, 4, 1, f); std::fwrite (&ba, 2, 1, f); std::fwrite (&bits, 2, 1, f);
    std::fwrite ("data", 1, 4, f); std::fwrite (&data, 4, 1, f);
    for (uint32_t i = 0; i < n; ++i) { int16_t a = (int16_t) std::clamp (L[i] * 32767.0f, -32767.0f, 32767.0f), b = (int16_t) std::clamp (R[i] * 32767.0f, -32767.0f, 32767.0f); std::fwrite (&a, 2, 1, f); std::fwrite (&b, 2, 1, f); }
    std::fclose (f);
}
int main()
{
    const int sr = 44100, len = sr * 4; int fails = 0;
    std::mt19937 rng (3); std::uniform_real_distribution<float> u (-1, 1);
    std::vector<float> noise (len), saw (len);
    for (int i = 0; i < len; ++i)
    {
        const float env = std::exp (-(float) (i % (sr / 2)) / (sr * 0.05f));          // a hit every half second
        noise[i] = u (rng) * env * 0.5f;
        const float ph = std::fmod (i * 55.0f / sr, 1.0f);                             // A1 saw bass
        saw[i] = (2 * ph - 1) * 0.3f;
    }
    struct Case { const char* name; float color; int q; bool spectral; int oct; std::array<bool, 12> notes; const std::vector<float>* in; };
    std::array<bool, 12> em { 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1 }, all; all.fill (true);
    Case cases[] = { { "cw_hits_eminor.wav", 0.85f, 1, true, 0, em, &noise }, { "cw_hits_extreme.wav", 1.8f, 1, true, 0, em, &noise },
                     { "cw_bass_color.wav", 1.0f, 1, false, -1, em, &saw }, { "cw_lowlatency_chromatic.wav", 2.0f, 0, true, 0, all, &noise } };
    for (auto& c : cases)
    {
        cw::Engine e; e.reset (sr);
        cw::Settings s; s.color = c.color; s.quality = c.q; s.spectral = c.spectral; s.scale = c.notes; s.octave = c.oct;
        std::vector<float> L (*c.in), R (*c.in);
        auto t0 = std::chrono::steady_clock::now();
        for (int p = 0; p < len; p += 128) { const int n = std::min (128, len - p); e.process (&L[p], &R[p], &L[p], &R[p], n, s); }
        const double ms = std::chrono::duration<double, std::milli> (std::chrono::steady_clock::now() - t0).count();
        float peak = 0; bool bad = false;
        for (int i = 0; i < len; ++i) { if (! std::isfinite (L[i])) bad = true; peak = std::max (peak, std::fabs (L[i])); }
        std::printf ("%-30s peak %.2f  cpu %.1f%% of real time\n", c.name, peak, ms / 40.0);
        if (bad || peak < 0.01f || peak > 8.0f) ++fails;
        wav (c.name, L, R, sr);
    }
    std::printf (fails ? "FAIL\n" : "ALL OK\n");
    return fails;
}
