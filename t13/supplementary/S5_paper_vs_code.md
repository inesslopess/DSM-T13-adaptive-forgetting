# S5 — Consequent of ENF-UnimSafe: paper description and repository code

**Paper.** The FUZZ-IEEE 2026 UnimNeuron paper describes the Safe consequent as a damped recursive least-squares (RLS) update of a zero-order Takagi–Sugeno score matrix: Sec. IV-A2, Eq. (10) gives $s(x) = \phi(x)^\top W$, and Sec. IV-B, Eq. (12) gives "a damped RLS update $W \leftarrow W + \alpha_s K e^\top$". (Confirmed against the paper PDF on 6 Dec 2026; the M8 report's citation [1, Sec. IV-B] is correct.)

**Repository code** (`ENF_UnimNeuron_Safe.py`, pinned commit `668ab69`, unchanged in `t13/baseline/`). The code contains no RLS state, meaning no parameter vector and no covariance matrix. `grep -i -E "rls|recursive|damped|covariance"` finds nothing in the file. Each rule keeps a class-count histogram:

| What | Where (line) | Code |
|---|---|---|
| Per-rule state | 52 | `class_counts: np.ndarray  # (C,) exponentially weighted counts` |
| Initialisation at rule creation | 284–285 | one-hot: `class_counts[y] = 1.0` |
| Update (only rules that pass the gates in `_safe_update_consequents`, line 342) | 360, 362 | `r.class_counts *= self.forget_counts`, then `r.class_counts[y] += act` |
| Class distribution of a rule | 54–58 | counts / sum; uniform if the sum is 0 |
| Prediction | 385–405 | `argmax` of the activation-weighted average of the rules' class distributions |

**Consequence for T13.** The forgetting factor λ (`forget_counts`, 0.99) is a decay applied to these counts at each update, not the forgetting factor of an RLS estimator. As agreed with the instructor, T13 studies the repository implementation as the reference, and the paper says so in its Baseline section.

Two neighbouring behaviours are shown elsewhere: the update gates (`act_min_update`, E2) and the all-zero tie (S6).

## Other differences between the paper and the code (checked against the paper PDF, 6 Dec 2026)

| Paper | Code (`ENF_UnimNeuron_Safe.py`, `668ab69`) | Relevance for T13 |
|---|---|---|
| Sec. IV-A1(a): in ENF-UnimSafe the feature weights "are adapted online using a local separability criterion", "allowing each rule to emphasize the most informative variables". | One global weight vector, from the last 200 samples, refreshed every 50 samples (line 278) and copied only into a rule when it is created (line 283); before the first refresh it is 1/d (line 194). Existing rules never change their weights. | Mechanism: in 34 of 40 replayed runs the five surviving rules still have w = 1/d, which bounds their activations (`rule_weights_check.py`, Discussion). The paper's own Elec2 example rule 5 has all eight weights 0.12, close to 1/8. |
| Sec. IV-B, Eq. (11): a "safe" update accepts a change of an antecedent parameter (centre, radius, neuron parameters) only if it and the change in activation are bounded (η_s, γ_s). | Centre and radius updates in `_update_one` have no such bound. The only gates are in `_safe_update_consequents` (lines 349–355): the strongest activation must reach `act_min_update`, and a rule's counts are updated only if its activation is ≥ 0.5·`act_min_update`·max and its Chebyshev distance ≤ `dist_safe_factor`·σ. The paper's `safe_threshold` = 0.07 (Sec. V-C) is never read (S1). | The gate T13 varies in E2 is `act_min_update`, the code's actual gate. |
| Sec. IV-A3: when the rule budget is exceeded, "the least relevant rule is removed". | The rule with the smallest support is removed (`np.argmin(supports)`, line 292); a new rule has support 1, so it is usually the one removed. | Explains why the early rules survive (Discussion). |
| Sec. V-C: Safe uses "a drift sensitivity of 0.35" (and PA a margin threshold and decay rate). | Accepted through `**kwargs`, never read (S1). | No drift handling is active in the published configuration. |
| Sec. V-B1: ConceptDrift-Agrawal is listed as a stream with "gradual drift". | Both generators use classification function 0 (S4). | Used only as a stationary control. |

