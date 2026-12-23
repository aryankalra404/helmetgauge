"""Does T5 (seeing a 15-point rise) depend on how many pictures there are? The round 2 pictures, judged by the practice model that never
trained on them, all 240 at once and in random halves of 120. Worked out after the test, so it is an explanation and not a result. -> data/set_size.json"""
import json, sys
import numpy as np
from helmetgauge.riders import count_of
from helmetgauge.stats import check_weights, compare, wearing_rate
lab = json.load(open("data/test3_labels.json")); out = json.load(open("local/demo_predictions.json")); rng = np.random.default_rng(7); hn = lambda s: (s.count("H") + s.count("N"), s.count("N"))
def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1])); return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)
U = []
for f in sorted(out):
    R = [r for r in lab if r["frame"] == f]; c = sorted(((iou(r["box"], v["box"]), i, j) for i, r in enumerate(R) for j, v in enumerate(out[f])), reverse=True); u, w = set(), set()
    for s, i, j in c:
        if s >= .5 and i not in u and j not in w: u.add(i); w.add(j); U.append((f, count_of(out[f][j]), hn(R[i]["label"])))
F = np.array([u[0] for u in U]); A = np.array([u[1] for u in U]); H = np.array([u[2] for u in U], float); idx = {f: np.where(F == f)[0] for f in set(F)}
def seen(fl, m, runs):
    i0 = np.concatenate([idx[f] for f in fl]); t0 = 1 - H[i0, 1].sum() / H[i0, 0].sum()
    def rate_if(d): k = np.where(H[i0, 1] > 0, 1 - d, 1.0); return 1 - (H[i0, 1] * k).sum() / (H[i0, 0] * k).sum()
    drop = min(np.linspace(0, 1, 201), key=lambda d: abs(rate_if(d) - t0 - .15))
    def draw(d=0.0):
        ii, ff = [], []
        for n, f in enumerate(rng.choice(fl, len(fl))):
            for i in idx[f]:
                if not (H[i, 1] and rng.random() < d): ii.append(i); ff.append(n)
        w = check_weights(A[ii]); k = set(np.argsort(rng.exponential(size=len(ii)) / w)[:m].tolist()); return wearing_rate(np.array(ff), A[ii], [tuple(H[i]) if n in k else None for n, i in enumerate(ii)], weights=w)
    return np.mean([compare(draw(), draw(drop))["verdict"] == "rose" for _ in range(runs)])
fl = sorted(idx); r = {}
for m in (100, 150): r[f"240 pictures, {m} checks"] = round(100 * float(seen(fl, m, 400)), 1); r[f"120 pictures, {m} checks"] = round(100 * float(np.mean([seen(list(rng.permutation(fl)[:120]), m, 40) for _ in range(10)])), 1)
json.dump(r, open("data/set_size.json", "w"), indent=1); print(r)
