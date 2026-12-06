"""S7b: fit the eFS baselines used by exp_sota_comparison.py and report success or the error.

Needs only numpy and evolvingfuzzysystems (not the T13 package), so it can run in a throwaway environment:
    python -m venv v && v/bin/pip install numpy==2.4.6 evolvingfuzzysystems==0.1.5
    v/bin/python -I supplementary/S7b_efs_numpy_check.py
Results on 6 Dec 2026: numpy 2.2.6 and 2.3.5: all ok; numpy 2.4.0 (yanked), 2.4.6 and 2.5.5: all fail.
"""
import numpy as np
from evolvingfuzzysystems.eFS import ePL, ePL_plus, eMG, exTS, Simpl_eTS

print("numpy", np.__version__)
rng = np.random.default_rng(0)
X = rng.random((300, 3))
y = (X[:, 0] + X[:, 1] > 1).astype(float)
for M in (ePL, ePL_plus, exTS, Simpl_eTS, eMG):
    try:
        m = M()
        m.fit(X[:200], y[:200])
        m.predict(X[200:201])
        print(f"{M.__name__:10s} ok")
    except Exception as e:
        print(f"{M.__name__:10s} FAILED: {type(e).__name__}: {str(e)[:100]}")
