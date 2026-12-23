"""Round 5: can the tool see a rise in India? Scores the 240 new photos once, by the marks in docs/TEST-PLAN.md. -> data/test5_results.json"""
import glob, json, os
import numpy as np
from helmetgauge.project import need
from helmetgauge.riders import count_of
from helmetgauge.vision import NO_HELMET_LINE
from rises import draw, hn, iou, many, photos, ready
if __name__ == "__main__":
    LAB, PRED = "data/test5_labels.json", "data/test5_predictions.json"; lab, out = json.load(open(LAB)), {}
    for f in sorted(glob.glob("local/test5_out_*.json")): out.update(json.load(open(f)))
    if out: json.dump(out, open(PRED, "w"))
    else: out = json.load(open(PRED))  # a stranger scores the saved predictions
    frames = sorted({r["frame"] for r in lab}); assert set(out) == set(frames); rng = np.random.default_rng(2027); res = {}; by = {f: [r for r in lab if r["frame"] == f] for f in frames}; match = {}
    for f in frames:
        u, w = set(), set()
        for s, i, j in sorted(((iou(r["box"], v["box"]), r["i"], j) for r in by[f] for j, v in enumerate(out[f])), reverse=True):
            if s >= .5 and i not in u and j not in w: u.add(i); w.add(j); match[i] = out[f][j]
    cut = {"everyone": lambda l: l, "drivers": lambda l: l[:1], "passengers": lambda l: l[1:]}; role = {"everyone": None, "drivers": "driver", "passengers": "passenger"}
    for n in cut:  # computer alone
        e = np.array([np.sum([hn(cut[n](r["label"])) for r in by[f]], 0) for f in frames], float); a = np.array([np.sum([count_of(v, role[n]) for v in out[f]] or [(0, 0)], 0) for f in frames])
        w = lambda x: 100 - 100 * x[:, 1].sum() / x[:, 0].sum(); b = [w(a[k]) - w(e[k]) for k in (rng.integers(0, len(frames), len(frames)) for _ in range(1000))]
        res[n] = dict(eye=w(e), computer=w(a), error=w(a) - w(e), range=list(np.percentile(b, [2.5, 97.5])), people=int(e[:, 0].sum()))
    S = [r for r in lab if r["label"] in ("H", "N")]
    say = lambda r: None if not (v := match.get(r["i"])) or v["ridden"] < .5 else "N" if v["no_driver"] > NO_HELMET_LINE else "H"
    G = [(r["label"], say(r)) for r in S]; b, h = (np.mean([y == x for x, y in G if x == k]) for k in "NH")
    res["single riders"] = dict(riders=len(S), bare=sum(x == "N" for x, _ in G), finds_bare=100 * b, passes_helmet=100 * h, balanced=50 * (b + h), missed=sum(y is None for _, y in G))
    u = photos(LAB, PRED); U = np.array([x[0] for x in u]), np.array([x[1] for x in u], float), np.array([x[2] for x in u], float); D = ready(*U); t = 1 - U[2][:, 1].sum() / U[2][:, 0].sum()
    e = [100 * abs(draw(np.random.default_rng(s), D, "new", 100, fixed=D[4]).rate - t) for s in range(1000)]; res["after 100 checks"] = dict(vehicles=len(U[0]), middle_error=float(np.median(e)), worst_tenth=float(np.percentile(e, 90)))
    print(json.dumps(res, indent=1, default=float), flush=True)
    for r in ("alike", "older", "new"): res[r] = many(U, r, 100); print(r, res[r], flush=True)
    n = need(t, .15, False); g = int(np.ceil(n["film"] / (U[2][:, 0].sum() / len(D[4])))); res["advice"] = n | dict(photos=g); res["following the advice"] = many(U, "new", n["checks"], g); print(res["advice"], res["following the advice"])
    json.dump(res, open("data/test5_results.json", "w"), indent=1, default=float)
