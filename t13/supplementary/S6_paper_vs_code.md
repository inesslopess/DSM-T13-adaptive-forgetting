# S6 — Consequent of ENF-UnimSafe: paper description and repository code

**Paper.** The FUZZ-IEEE 2026 UnimNeuron paper describes the Safe consequent as a damped recursive least-squares (RLS) update. Our M8 report cites this as [1, Sec. IV-B]; check the section number against the published PDF before the final paper.

**Repository code** (`ENF_UnimNeuron_Safe.py`, pinned commit `668ab69`, unchanged in `t13/baseline/`). The code contains no RLS state, meaning no parameter vector and no covariance matrix. `grep -i -E "rls|recursive|damped|covariance"` finds nothing in the file. Each rule keeps a class-count histogram:

| What | Where (line) | Code |
|---|---|---|
| Per-rule state | 52 | `class_counts: np.ndarray  # (C,) exponentially weighted counts` |
| Initialisation at rule creation | 284–285 | one-hot: `class_counts[y] = 1.0` |
| Update (only rules that pass the gates in `_safe_update_consequents`, line 342) | 360, 362 | `r.class_counts *= self.forget_counts`, then `r.class_counts[y] += act` |
| Class distribution of a rule | 54–58 | counts / sum; uniform if the sum is 0 |
| Prediction | 385–405 | `argmax` of the activation-weighted average of the rules' class distributions |

**Consequence for T13.** The forgetting factor λ (`forget_counts`, 0.99) is a decay applied to these counts at each update, not the forgetting factor of an RLS estimator. As agreed with the instructor, T13 studies the repository implementation as the reference, and the paper says so in its Baseline section.

The neighbouring behaviours are shown by the scripts: the update gates (`act_min_update`, E2), the all-zero tie (S8) and the frozen rule base (S3).
