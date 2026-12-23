"""Why the app now picks riders and unsure vehicles for checking, on used-up data only (none of this is a test result).
Compares three ways to pick: all alike, the older rule, the new rule. -> data/picking_rule.json"""
import json
from rises import many, sets
if __name__ == "__main__":
    out = {}
    for k, U in sets().items():
        for m in (100, 150):
            for r in ("alike", "older", "new"): x = out[f"{k} {m} {r}"] = many(U, r, m, runs=960); print(f"{k:8s} {m} checks {r:6s} rise seen {x['rise_seen']:.0f}%  false alarms {x['false_alarms']:.1f}%  range holds {x['range_holds']:.0f}%  error {x['error']:.1f}", flush=True)
    x = out["myanmar 100 new, 120 clips"] = many(sets()["myanmar"], "new", 100, 120, 960); print("120 clips", x)
    json.dump(out, open("data/picking_rule.json", "w"), indent=1)
