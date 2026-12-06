"""S4: the paper's ConceptDrift_Agrawal stream has no concept change.

`exp_sota_comparison.py` (lines ~288-294) builds ConceptDriftStream(Agrawal(seed=1) -> Agrawal(seed=2),
seed=42, position=2500, width=1000). Both Agrawal generators use River's default classification_function=0
(age < 40 or age >= 60), so only the random seed of the inputs changes, not the labelling rule.

Evidence: (1) the classification function of both generators; (2) on the 20,000 samples used in the paper
(mode "complete"), the share of labels that follow function 0, recomputed from each sample's age, and the
class-1 rate before and after the nominal switch point.
"""
import numpy as np
from river.datasets import synth

from _common import header, save

header("S4", "ConceptDrift_Agrawal (paper construction): is there a concept change?")
old, new = synth.Agrawal(seed=1), synth.Agrawal(seed=2)
print(f"classification_function: stream = {old.classification_function}, drift_stream = {new.classification_function}")
g = synth.ConceptDriftStream(stream=old, drift_stream=new, seed=42, position=2500, width=1000)
age, y = [], []
for x, label in g.take(20000):
    age.append(x["age"]); y.append(int(label))
age, y = np.asarray(age), np.asarray(y)
f0 = ((age < 40) | (age >= 60)).astype(int)            # River Agrawal function 0
print(f"labels that follow function 0: {np.mean(y == f0):.2%} of {len(y):,} samples "
      f"(before 2,500: {np.mean(y[:2500] == f0[:2500]):.2%}; after: {np.mean(y[2500:] == f0[2500:]):.2%})")
print(f"class-1 rate: first 2,500 = {y[:2500].mean():.3f}, after 2,500 = {y[2500:].mean():.3f}, "
      f"[1,500, 3,500) transition = {y[1500:3500].mean():.3f}")
save("S4", functions=[old.classification_function, new.classification_function], n=len(y),
     share_function0=float(np.mean(y == f0)), rate_before=float(y[:2500].mean()), rate_after=float(y[2500:].mean()))
print("T13 therefore uses this construction only as a stationary control (cda_stationary, PROTOCOL §3).")
