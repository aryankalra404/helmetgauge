"""Used-up data as lists of units, for trying ways to see a rise. A unit is one two-wheeler: its picture or clip, what the computer says
(people, people without a helmet) and what the labels say. Nothing here may be quoted as a test result."""
import importlib, json, sys
import numpy as np
from helmetgauge.riders import count_of
hn = lambda s: (s.count("H") + s.count("N"), s.count("N"))
def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1])); return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)
def photos(labels, preds):
    lab, out, U = json.load(open(labels)), json.load(open(preds)), []
    for f in sorted(out):
        R = [r for r in lab if r["frame"] == f]; c = sorted(((iou(r["box"], v["box"]), i, j) for i, r in enumerate(R) for j, v in enumerate(out[f])), reverse=True); u, w = set(), set()
        for s, i, j in c:
            if s >= .5 and i not in u and j not in w: u.add(i); w.add(j); U.append((f, count_of(out[f][j]), hn(R[i]["label"])))
    return U
def video(folder="local/myanmar/test_final", place=None):
    S = importlib.import_module("25_score_video"); D = S.load("test", folder); S.judged(D)
    return [(d["clip"], count_of(r["j"]), tuple(S.people(d["name"].get(g, "")))) for d in D if place in (None, d["place"]) for r, g in zip(d["R"], d["near"])]
def sets():
    q = dict(india2=photos("data/test3_labels.json", "local/demo_predictions.json"), india3=photos("data/test4_labels.json", "data/test4_predictions.json"), myanmar=video())
    return {k: (np.array([u[0] for u in U]), np.array([u[1] for u in U], float), np.array([u[2] for u in U], float)) for k, U in q.items()}

# ---- a drive that works, made on the computer: draw a "before" and an "after" from the same pictures or clips; in "after", bare-headed vehicles are dropped by chance until wearing is 15 points higher
from helmetgauge import stats as S
RULES = dict(alike=lambda A: np.ones(len(A)), older=S.check_weights, new=S.who_to_check)
def draw(rng, D, rule, m, groups=None, drop=0.0, fixed=None):
    F, A, H, idx, names = D; ii, ff = [], []
    for n, f in enumerate(fixed if fixed is not None else rng.choice(names, groups or len(names))):
        for i in idx[f]:
            if not (H[i, 1] and rng.random() < drop): ii.append(i); ff.append(n)
    w = RULES[rule](A[ii]); c = set(np.argsort(rng.exponential(size=len(ii)) / w)[:m].tolist())
    return S.wearing_rate(np.array(ff), A[ii], [tuple(H[i]) if n in c else None for n, i in enumerate(ii)], weights=w)
def ready(F, A, H): idx = {f: np.where(F == f)[0] for f in sorted(set(F))}; return F, A, H, idx, sorted(idx)
def dropping(H, rise):
    t = lambda d: (lambda q: 1 - (H[:, 1] * q).sum() / (H[:, 0] * q).sum())(np.where(H[:, 1] > 0, 1 - d, 1.0)); return min(np.linspace(0, 1, 401), key=lambda d: abs(t(d) - t(0) - rise)), t(0)
def power(a):
    (F, A, H), rule, m, groups, runs, seed = a; rng = np.random.default_rng(seed); D = ready(F, A, H); d, t = dropping(H, .15); say = lambda x, y: S.compare(x, y)["verdict"]; q = np.zeros(4); e = []
    for _ in range(runs):
        b, same, up = draw(rng, D, rule, m, groups), draw(rng, D, rule, m, groups), draw(rng, D, rule, m, groups, d)
        q += say(b, up) == "rose", say(b, same) != "too small to tell", int(b.low <= t <= b.high) + int(same.low <= t <= same.high), 1; e += [b.rate - t, same.rate - t]
    return q, e
def likeness(U):
    """One place at a time: how much wider the doubt is than for riders who have nothing to do with each other (1 = no wider)."""
    F, A, H = U; P = np.array([f.rsplit("_", 1)[0] for f in F]); out = {}
    for p in sorted(set(P)):
        h, f = H[P == p], F[P == p]; T = h[:, 0].sum(); R = h[:, 1].sum() / T; out[p] = (float(S._cluster_var((h[:, 1] - R * h[:, 0]) / T, f)[0] * T / (R * (1 - R))), int(T))
    return out, float(np.average([x[0] for x in out.values()], weights=[x[1] for x in out.values()]))
def many(U, rule, m, groups=None, runs=2000, workers=8):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as p: R = list(p.map(power, [(U, rule, m, groups, runs // (workers * 2), s) for s in range(workers * 2)]))
    q = sum(r[0] for r in R); e = np.concatenate([r[1] for r in R]); return dict(rise_seen=float(100 * q[0] / q[3]), false_alarms=float(100 * q[1] / q[3]), range_holds=float(50 * q[2] / q[3]), error=100 * float(np.sqrt(np.mean(e**2))), runs=int(q[3]))
