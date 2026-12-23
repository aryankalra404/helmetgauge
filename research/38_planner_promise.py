"""Does the planner's advice ("this many pictures to check, this many riders on video") really catch a 15-point rise 8 times in 10?
Used-up data only, one place at a time where a place has enough clips. -> data/planner_promise.json"""
import json
import numpy as np
from helmetgauge.project import need
from rises import many, sets
if __name__ == "__main__":
    Q, out = sets(), {}; P = lambda U, p: tuple(x[np.array([f.rsplit("_", 1)[0] == p for f in U[0]])] for x in U)
    T = dict(india2=Q["india2"], india3=Q["india3"]) | {p: P(Q["myanmar"], p) for p in ("Bago_urban", "Pakokku_urban", "Bago_highway")}
    for k, U in T.items():
        F, A, H = U; R = 1 - H[:, 1].sum() / H[:, 0].sum(); n = need(R, .15, False); g = int(n["film"] / (H[:, 0].sum() / len(set(F)))); x = many(U, "new", n["checks"], g, 960)
        out[k] = dict(wearing=100 * R, advice=n, pictures_or_clips=g, **x); print(k, n, g, f"rise seen {x['rise_seen']:.0f}%  false alarms {x['false_alarms']:.1f}%", flush=True)
    json.dump(out, open("data/planner_promise.json", "w"), indent=1, default=float)
