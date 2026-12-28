// The model of third_party/shiu2024/model.py, one trial at a time, giving the same spikes as Brian2.
//
// Order inside one time step, as Brian2 runs it: (1) every neuron's v and g move forward, unless the neuron is
// refractory; (2) neurons above threshold spike; (3) spikes sent `delay` steps ago arrive and change g;
// (4) the random input kicks v of the stimulated neurons; (5) neurons that spiked are reset.
// Input that reaches a neuron while it is refractory, or in the step in which it spikes, is lost.
//
// Speed: a neuron that has never received anything is at rest, and all such neurons have the same v. They are
// followed as one number, and only neurons that have been reached are stored and updated.
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>

extern "C" {

struct Params {
    double g_decay;          // g after one step = g_decay * g
    double v_const, v_g, v_v;  // v after one step = v_const + (v_g * g + v_v * v)
    double v_0, v_th, v_rst;
    double kick;             // jump of v for one random input event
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
                  const double *uniforms, int64_t n_uniforms, int32_t *counts, int32_t *n_awake)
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
    for (int32_t k = 0; k < n_stim; k++) { is_stim[stim[k]] = 1; if (slot[stim[k]] < 0) wake(stim[k]); }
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
            for (int32_t i : sent[(t - D) % (D + 1)])
                for (int64_t q = ptr[i]; q < ptr[i + 1]; q++) {
                    const int32_t j = post[q];
                    int32_t s = slot[j];
                    if (s < 0) s = wake(j);
                    if (last[s] == t || (!is_stim[j] && t - last[s] < P->refractory)) continue;
                    if (P->direct) v[s] += w[q]; else g[s] += w[q];
                }
        }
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
}
