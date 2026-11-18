# UnimNeuron baseline: code audit (what the runnable code actually does)

Source: pinned repo commit `668ab69fa7cf121a4be3bda4432b95cbc51c3447` (Week 8 "Inside UnimNeuron" package, SHA-256 verified) and its instructor notes. The code differs from the paper in places; the course asks teams to state such differences, not silently repair them.

## Antecedent (Safe and PA)
- `gaussian_membership`: a = exp(−(x−c)²/2σ²) with **one scalar σ per rule** (not per-feature).
- Relevance transform: **h = w·a + (1−w)·e**. h − e = w(a − e), so for w > 0 the regime never flips; w only rescales magnitude.
- `unim_aggregate(h, e)`: all h ≤ e → min (AND); all h ≥ e → max (OR); otherwise mean (COMP). All exactly e → mean.
- e is fixed (default 0.5), not learned online.

## Structure (ADPA-style, both)
- Global running mean and mean of ‖x‖² (cumulative, never forget) → σ_g = sqrt(2(E‖x‖² − ‖μ‖²))/2.
- New rule if x is farther from the global mean (Chebyshev) than all centres or closer than all; else nearest rule (Chebyshev) updated if distance < σ_g, else new rule.
- Update: centre = running mean with step 1/support (no forgetting); σ ← 0.8σ + 0.2σ_g.
- `max_rules`: after creation, the **least-supported rule is deleted** — usually the just-created one (support 1). Under drift a capped model may be unable to keep new-region rules.

## Safe consequent (`_safe_update_consequents`)
- Per-rule class histograms. Skip if max activation < `act_min_update` (0.3). A rule is updated if activation ≥ 0.5·0.3·max_act and Chebyshev distance ≤ 3σ: counts × `forget_counts` (0.99) then counts[y] += activation. **Forgetting applies only to rules that pass the gate.**
- Prediction = argmax Σ (normalised activation × rule class-probabilities).
- The paper describes a damped RLS; the code uses histograms.

## Safe feature weights
- `FeatureSeparabilityBuffer` (last 200 samples, between/within variance ratio, w = 0.2 + 0.8·sep/max) recomputed **every 50 samples as one global vector**, copied only into **newly created rules**. Before the first refresh w = 1/d.

## Safe merge
- New rule merged into its most similar rule if similarity ≥ 0.7, n_rules > 5 **and both supports ≥ 10**. A new rule has support 1 → **with defaults, merges never happen**.

## PA consequent
- φ = [1, normalised activations]; W (1+R)×C; multiclass PA-I (τ = min(C, loss/(2‖φ‖²))); passive when correct with margin ≥ 1. w = 1 (h = a). No merging.
- **Bug:** with a binding `max_rules`, a rule at any index is deleted but `_ensure_W_dim` only trims rows by count → W rows misaligned with rules. Run PA uncapped, or fix as a separate tested extension.

## Other facts
- `random_state` creates an RNG that is **never used** → models are deterministic; repetitions must vary the stream seed.
- Unused arguments: `alpha_add`, `lambda_sim`, `buffer_size_similarity` (and `tau_merge` in PA).
- No rules → predicts class 0.
- Week 8 sensitivity (one synthetic 2-D stream): Safe `act_min_update` 0.8 → accuracy 0.997 vs 0.853 at 0.3 — strong, unexplained effect.
