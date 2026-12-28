// The model of third_party/shiu2024/model.py, one trial at a time, giving the same spikes as Brian2.
//
// Order inside one time step, as Brian2 runs it: (1) every neuron's v and g move forward, unless the neuron is
// refractory; (2) neurons above threshold spike; (3) spikes sent `delay` steps ago arrive and change g;
// (4) the random input kicks v of the stimulated neurons; (5) neurons that spiked are reset.
// Input that reaches a neuron while it is refractory, or in the step in which it spikes, is lost.
//
// With background noise the neurons are stepped with Euler's method, as in flylite, plus a normal random step of v.
//
// Speed: a neuron that has never received anything is at rest, and all such neurons have the same v. They are
// followed as one number, and only neurons that have been reached are stored and updated.
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cmath>

// Normal random numbers, 256 at a time: xoshiro128+ in 16 independent lanes, then Box-Muller.
typedef uint32_t Lanes __attribute__((vector_size(64)));  // 16 numbers handled as one, in GCC and Clang
struct Normals {
    Lanes s[4];
    explicit Normals(uint64_t seed) {
        for (int i = 0; i < 4; i++) for (int l = 0; l < 16; l++) {  // splitmix64
            uint64_t z = (seed += 0x9e3779b97f4a7c15ULL);
            z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
            s[i][l] = (uint32_t)((z ^ (z >> 31)) >> 32);
        }
    }
    void fill(float *out) {
        uint32_t r[256];
        Lanes s0 = s[0], s1 = s[1], s2 = s[2], s3 = s[3];
        for (int b = 0; b < 256; b += 16) {
            const Lanes sum = s0 + s3, t = s1 << 9;
            std::memcpy(r + b, &sum, sizeof sum);
            s2 ^= s0; s3 ^= s1; s1 ^= s2; s0 ^= s3;
            s2 ^= t; s3 = (s3 << 11) | (s3 >> 21);
        }
        s[0] = s0; s[1] = s1; s[2] = s2; s[3] = s3;
        // Box-Muller with its own log and sine, because calls to the maths library would stop the compiler from doing
        // eight or more at a time. Errors stay below 4e-6. The angle is drawn in one quarter turn; two bits give the signs.
        int32_t e[128], bits[128];
        float u[128], m[128], x[128], y[128];
        for (int i = 0; i < 128; i++) u[i] = ((int32_t)(r[i] >> 9) + 0.5f) * (1.0f / 8388608.0f);
        std::memcpy(bits, u, sizeof u);
        for (int i = 0; i < 128; i++) { e[i] = (bits[i] - 0x3f3504f3) >> 23; bits[i] -= e[i] * (1 << 23); }
        std::memcpy(m, bits, sizeof m);
        for (int i = 0; i < 128; i++) {
            const float f = (m[i] - 1.0f) / (m[i] + 1.0f), f2 = f * f;
            const float ln = e[i] * 0.69314718f + 2.0f * f * (1.0f + f2 * (0.33333333f + f2 * (0.2f + f2 * (0.14285714f + f2 * 0.11111111f))));
            m[i] = -2.0f * ln;
        }
        for (int i = 0; i < 128; i++) m[i] = std::sqrt(m[i]);
        for (int i = 0; i < 128; i++) {
            x[i] = ((int32_t)(r[128 + i] >> 9) + 0.5f) * (1.57079633f / 8388608.0f);
            y[i] = 1.57079633f - x[i];
        }
        for (float *q : {x, y})
            for (int i = 0; i < 128; i++) {
                const float a = q[i], a2 = a * a;
                q[i] = a * (1.0f + a2 * (-1.66666667e-1f + a2 * (8.33333333e-3f + a2 * (-1.98412698e-4f + a2 * 2.75573192e-6f))));
            }
        for (int i = 0; i < 128; i++) {
            out[i] = m[i] * x[i] * (1.0f - (float)((r[128 + i] >> 7) & 2));
            out[128 + i] = m[i] * y[i] * (1.0f - (float)((r[128 + i] >> 6) & 2));
        }
    }
};

extern "C" {

struct Params {
    double g_decay;          // g after one step = g_decay * g
    double v_const, v_g, v_v;  // v after one step = v_const + (v_g * g + v_v * v)
    double v_0, v_th, v_rst;
    double kick;             // jump of v for one random input event
    double noise;            // standard deviation of the random step of v, 0 for a quiet brain
    double poi_one[2];       // the uniform number above which an input event happens, for the two input groups
    double poi_two[2];       // guard Brian2's sampler uses against rounding (a redraw)
    int32_t delay, refractory;  // in steps
    int32_t steps;
    int32_t direct;          // 1: input changes v instead of g (no synaptic filter)
};

// ptr/post/w: outgoing connections of each neuron, in the connection table's order.
// stim: stimulated neurons in the order Brian2 visits them; stim_group: 0 or 1.
// uniforms: random numbers in order. Returns how many were used, or -1 if there were too few.
int64_t run_trial(const Params *P, int32_t n, const int64_t *ptr, const int32_t *post, const double *w,
                  int32_t n_stim, const int32_t *stim, const int32_t *stim_group,
                  const double *uniforms, int64_t n_uniforms, uint64_t noise_seed, int32_t *counts, int32_t *n_awake)
{
    const int32_t D = P->delay;
    std::vector<int32_t> slot(n, -1), who, last;
    std::vector<double> v, g;
    std::vector<uint8_t> is_stim(n, 0);
    who.reserve(n); last.reserve(n); v.reserve(n); g.reserve(n);
    const int32_t NEVER = -1000000000;
    double v_rest = P->v_0;
    auto wake = [&](int32_t i) {
        int32_t s = (int32_t)who.size();
        slot[i] = s; who.push_back(i); last.push_back(NEVER); v.push_back(v_rest); g.push_back(0.0);
        return s;
    };
    const bool noisy = P->noise > 0;
    if (noisy) for (int32_t i = 0; i < n; i++) wake(i);  // nobody is at rest
    for (int32_t k = 0; k < n_stim; k++) { is_stim[stim[k]] = 1; if (slot[stim[k]] < 0) wake(stim[k]); }
    Normals normals(noise_seed);
    float z[256];
    std::vector<std::vector<int32_t>> sent(D + 1);  // neurons that spiked, by step modulo D + 1
    std::vector<int32_t> refr, keep;                // slots that are refractory now
    std::vector<int32_t> spk;
    std::memset(counts, 0, sizeof(int32_t) * n);
    int64_t u = 0;
    const double a = P->g_decay, c = P->v_const, bg = P->v_g, bv = P->v_v, th = P->v_th;

    for (int32_t t = 0; t < P->steps; t++) {
        const int32_t m = (int32_t)who.size();
        double *V = v.data(), *G = g.data();
        spk.clear();
        // (1) state update; the refractory neurons are put back to their frozen state just below
        v_rest = c + ((bg * 0.0) + (bv * v_rest));
        keep.clear();
        for (int32_t b = 0; b < m; b += 256) {
            const int32_t e = std::min(b + 256, m);
            for (int32_t s = b; s < e; s++) {
                const double g0 = G[s];
                G[s] = a * g0;
                V[s] = c + ((bg * g0) + (bv * V[s]));
            }
            if (noisy) {
                normals.fill(z);
                for (int32_t s = b; s < e; s++) V[s] += P->noise * z[s - b];
            }
        }
        for (int32_t s : refr)
            if (t - last[s] < P->refractory) { V[s] = P->v_rst; G[s] = 0.0; keep.push_back(s); }
        refr.swap(keep);
        // (2) spikes; a refractory neuron sits at v_rst, below threshold
        for (int32_t b = 0; b < m; b += 256) {
            const int32_t e = std::min(b + 256, m);
            int any = 0;
            for (int32_t s = b; s < e; s++) any += V[s] > th;
            if (any) for (int32_t s = b; s < e; s++) if (V[s] > th) { spk.push_back(who[s]); last[s] = t; }
        }
        std::sort(spk.begin(), spk.end());  // Brian2 handles spikes in neuron order
        for (int32_t i : spk) {
            counts[i]++;
            if (!is_stim[i] && P->refractory > 0) refr.push_back(slot[i]);  // stimulated neurons have no refractory period
        }
        sent[t % (D + 1)] = spk;
        // (3) arrivals
        if (t >= D) {
            double *X = P->direct ? v.data() : g.data();  // both have room for all n, so waking never moves them
            for (int32_t i : sent[(t - D) % (D + 1)]) {
                if (noisy) {  // everybody is awake, in neuron order
                    for (int64_t q = ptr[i]; q < ptr[i + 1]; q++) X[post[q]] += w[q];
                    continue;
                }
                for (int64_t q = ptr[i]; q < ptr[i + 1]; q++) {
                    int32_t s = slot[post[q]];
                    if (s < 0) s = wake(post[q]);
                    X[s] += w[q];
                }
            }
        }
        // what a refractory neuron received is lost; neurons that spike now are reset in (5)
        for (int32_t s : refr) { v[s] = P->v_rst; g[s] = 0.0; }
        // (4) random input
        for (int32_t k = 0; k < n_stim; k++) {
            const int32_t s = slot[stim[k]], h = stim_group[k];
            if (last[s] == t) continue;
            int x;
            for (;;) {
                if (u >= n_uniforms) return -1;
                double U = uniforms[u++];
                x = 0;
                if (!(U > P->poi_one[h])) break;
                U -= P->poi_one[h];
                x = 1;
                if (!(U > P->poi_two[h])) break;
            }
            if (x) v[s] += P->kick;
        }
        // (5) reset
        for (int32_t i : spk) { v[slot[i]] = P->v_rst; g[slot[i]] = 0.0; }
    }
    *n_awake = (int32_t)who.size();
    return u;
}

// For the tests: m normal random numbers, m a multiple of 256.
void normals(uint64_t seed, int64_t m, float *out) {
    Normals z(seed);
    for (int64_t i = 0; i < m; i += 256) z.fill(out + i);
}
}
