"""Why the app now picks riders and unsure vehicles for checking, on used-up data only (none of this is a test result).
Compares three ways to pick: all alike, the older rule, the new rule. -> data/picking_rule.json"""
import json
import numpy as np
from rises import likeness, many, sets
if __name__ == "__main__":
    out = {}
    for k, U in sets().items():
        for m in (100, 150):
            for r in ("alike", "older", "new"): x = out[f"{k} {m} {r}"] = many(U, r, m, runs=960); print(f"{k:8s} {m} checks {r:6s} rise seen {x['rise_seen']:.0f}%  false alarms {x['false_alarms']:.1f}%  range holds {x['range_holds']:.0f}%  error {x['error']:.1f}", flush=True)
    x = out["myanmar 100 new, 120 clips"] = many(sets()["myanmar"], "new", 100, 120, 960); print("120 clips", x)
    each, mean = likeness(sets()["myanmar"]); print("likeness, one place at a time", round(mean, 2), each); out["likeness"] = dict(mean=mean, places=each)
    for k, (F, A, H) in sets().items():
        R = H[:, 1].sum() / H[:, 0].sum(); out["agrees " + k] = float(np.corrcoef(H[:, 1] - R * H[:, 0], A[:, 1] - R * A[:, 0])[0, 1]); print("agrees", k, round(out["agrees " + k], 2))
    json.dump(out, open("data/picking_rule.json", "w"), indent=1)
