"""S2: ENF-UnimPA with max_rules — the deleted rule and the weight rows can come apart.

W has one row per rule, in rule order (row 0 = bias, row k+1 = rule k). `_create_rule` (PA line ~200)
appends the new rule and deletes the least-supported rule with np.argmin, which returns the FIRST minimum,
so an older rule with support 1 is deleted before the new one. `_ensure_W_dim` (PA line ~134) only adds or
trims rows at the end by count. When the deleted rule is not the last one, the rules after it move up one
position while W keeps its rows: each of them then reads the weight row of the rule before it.

Evidence: the rule-to-row assignment is recorded just before and just after every deletion (W is not
changed in between), and every deletion of a non-last rule is counted.
"""
import numpy as np

from _common import EvolvingNeuroFuzzyUnimPA, header, save, stream

header("S2", "PA with a rule budget: deleted rule vs. weight rows")
X, y = stream("agrawal_abrupt", seed=0, n=3000, drift=1500)
m = EvolvingNeuroFuzzyUnimPA(n_features=X.shape[1], n_classes=2, max_rules=5, C=0.25)

events, first = [], None
orig = m._create_rule


def create_and_watch(x, sigma):
    before = list(m.rules)                       # rule objects in order, before the new rule is appended
    W_before = None if m.W is None else m.W.copy()
    orig(x, sigma)
    after = list(m.rules)
    if len(before) == m.max_rules:               # the budget was binding: one rule was deleted
        after_ids = {id(r) for r in after}       # identity, not ==: rules are dataclasses holding arrays
        missing = [j for j, r in enumerate(before) if id(r) not in after_ids]
        k = missing[0] if missing else len(before)   # len(before) = the just-created rule was deleted
        events.append(k)
        global first
        if first is None and k < len(before) and W_before is not None:   # any older rule
            first = (len(events), k, before, after, W_before, m.W.copy())


m._create_rule = create_and_watch
for t in range(len(y)):
    m.partial_fit(X[t:t + 1], y[t:t + 1])

ev = np.asarray(events)
newest = int((ev == m.max_rules).sum()) if len(ev) else 0
print(f"Deletions under max_rules = 5 over {len(y)} samples: {len(ev)}")
print(f"   the just-created rule was deleted: {newest};  an older rule was deleted: {len(ev) - newest}")
if first:
    i, k, before, after, Wb, Wa = first
    name = {id(r): f"R{j}" for j, r in enumerate(before)}
    name[id(after[-1])] = "NEW"
    print(f"\nFirst deletion of an older rule (deletion #{i}): position {k} ({name[id(before[k])]}) removed")
    print(f"   rules by position before: {[name[id(r)] for r in before]}")
    print(f"   rules by position after : {[name[id(r)] for r in after]}")
    print(f"   W rows before / after the deletion: {Wb.shape[0]} / {Wa.shape[0]}  (unchanged: {np.array_equal(Wb, Wa)})")
    print("   rule -> weight row it reads after the deletion (row = position + 1):")
    pos_before = {id(r): j for j, r in enumerate(before)}
    for p, r in enumerate(after):
        was = pos_before.get(id(r))
        own = f"its own row {was + 1}" if was == p else (f"row {p + 1}, which belonged to "
              f"{name[id(before[p])]}" if p < len(before) else "a new row")
        print(f"      {name[id(r)]:>3s}: {own}")
save("S2", samples=len(y), deletions=len(ev), older_deleted=len(ev) - newest,
     w_unchanged_at_first=bool(first and np.array_equal(first[4], first[5])))
print("\nRunning PA uncapped (max_rules=None) avoids this; the T13 experiments do so (PROTOCOL §2).")
