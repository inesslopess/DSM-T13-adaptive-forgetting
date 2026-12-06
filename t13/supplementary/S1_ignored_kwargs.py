"""S1: constructor arguments passed by the published scripts are accepted through **kwargs and not read.

Evidence: (1) the names do not appear in the constructors' parameter lists, and `kwargs` is never used
in the class bodies; (2) predictions are identical (same SHA-256) with and without these arguments,
including deliberately extreme values.
Published values: exp_sota_comparison.py / exp_ablation.py.
"""
import ast
import inspect

from _common import (REPO, EvolvingNeuroFuzzyUnimPA, EvolvingNeuroFuzzyUnimSafe, T13, digest, header,
                     prequential, save, stream)

header("S1", "published constructor arguments that the models do not read")
RESULT = {}
CASES = {
    "Safe": (EvolvingNeuroFuzzyUnimSafe, dict(max_rules=5, tau_merge=0.62),
             dict(safe_threshold=0.07, min_firing_for_update=0.05, drift_sensitivity=0.35),
             dict(safe_threshold=99.0, min_firing_for_update=99.0, drift_sensitivity=-99.0)),
    "PA": (EvolvingNeuroFuzzyUnimPA, dict(max_rules=None, C=0.25),
           dict(use_PA_I=True, margin_threshold=0.8, decay_rate=1e-2),
           dict(use_PA_I=False, margin_threshold=-99.0, decay_rate=99.0)),
}
for name, (cls, base, published, extreme) in CASES.items():
    src = inspect.getsource(cls)
    params = inspect.signature(cls.__init__).parameters
    uses_kwargs = any(isinstance(n, ast.Name) and n.id == "kwargs"
                      for n in ast.walk(ast.parse(src)))
    print(f"{name}: constructor ends in **kwargs = {params[list(params)[-1]].kind.name == 'VAR_KEYWORD'}; "
          f"'kwargs' used in the class body = {uses_kwargs}")
    for k in published:
        print(f"   {k:22s} named parameter: {k in params}; appears in source: {k in src}")
    X, y = stream(n=3000, drift=1500)
    hashes = {}
    for label, extra in (("without", {}), ("published", published), ("extreme", extreme)):
        hashes[label] = digest(prequential(cls(n_features=X.shape[1], n_classes=2, **base, **extra), X, y))
    print(f"   prediction SHA-256 (Agrawal abrupt, seed 0, 2,800 scored samples): {hashes}")
    print(f"   identical: {len(set(hashes.values())) == 1}\n")
    RESULT[name] = dict(n_ignored=len(published), identical=len(set(hashes.values())) == 1,
                        any_named_or_in_source=any(k in params or k in src for k in published))

calls = [l.strip() for f in ("exp_sota_comparison.py", "exp_ablation.py")
         for l in (REPO / f).read_text(encoding="utf-8").splitlines() if "drift_sensitivity" in l or "decay_rate" in l]
print("Where the published scripts pass them (lines containing drift_sensitivity / decay_rate):")
for l in calls[:6]:
    print("   ", l)
save("S1", **RESULT)
