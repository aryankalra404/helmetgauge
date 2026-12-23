"""After round 5, so not a test. If a user follows the planner's advice, is a 15-point rise seen at any starting rate? -> data/advice_by_start.json"""
import importlib, json
import numpy as np
from helmetgauge.project import need
from rises import many, photos, sets
Y = importlib.import_module("43_why_india")
if __name__ == "__main__":
    u = photos("data/test5_labels.json", "data/test5_predictions.json"); T = sets(); out = []; g = np.random.default_rng(2)
    T = {"round 2 photos": T["india2"], "round 5 photos": (np.array([x[0] for x in u]), np.array([x[1] for x in u], float), np.array([x[2] for x in u], float))}
    for start in (40, 50, 60, 70, 80):
        for n, U in T.items():
            V = Y.wear(U, start, g); a = need(start / 100, .15, False); m = int(np.ceil(a["film"] / (V[2][:, 0].sum() / len(set(V[0])))))
            r = many(V, "new", a["checks"], m, runs=800); q = many(V, "new", 100, 240, runs=800)
            out.append(dict(start=start, photos=n, wearing=Y.W(V[2]), checks=a["checks"], riders=a["film"], pictures=m, seen=r["rise_seen"], false_alarms=r["false_alarms"], holds=r["range_holds"], seen_100_checks_240_pictures=q["rise_seen"])); print({k: round(v, 1) if not isinstance(v, str) else v for k, v in out[-1].items()}, flush=True)
    json.dump(out, open("data/advice_by_start.json", "w"), indent=1, default=float)
