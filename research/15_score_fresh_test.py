"""Score round 2 against docs/TEST-PLAN.md. Prints everything and writes data/test3_results.json."""
import glob, json, sys
import numpy as np
from helmetgauge.stats import check_weights, compare, plan, wearing_rate
from helmetgauge.vision import NO_HELMET_LINE, ai_count

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
lab = json.load(open("data/test3_labels.json")); out = {}
for f in sorted(glob.glob("local/test3_out_*.json")): out.update(json.load(open(f)))
if out: json.dump(out, open("data/test3_predictions.json", "w"))
else: out = json.load(open("data/test3_predictions.json"))  # a stranger scores the saved predictions
assert set(out) == {r["frame"] for r in lab}
def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1]))
    return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)
hn = lambda s: (s.count("H") + s.count("N"), s.count("N"))
res, rng = {}, np.random.default_rng(2027)
frames = sorted(out); by = {f: [r for r in lab if r["frame"] == f] for f in frames}
match, pairs = {}, []  # label index -> found vehicle
for f in frames:
    c = sorted(((iou(r["box"], v["box"]), r["i"], j) for r in by[f] for j, v in enumerate(out[f])), reverse=True); u = set(); w = set()
    for s, i, j in c:
        if s >= .5 and i not in u and j not in w: u.add(i); w.add(j); match[i] = out[f][j]
L = {r["i"]: r for r in lab}

def rate_ci(fn):
    pt = fn(frames); b = [fn(list(rng.choice(frames, len(frames)))) for _ in range(1000)]; b = [x for x in b if np.isfinite(x)]
    return round(100 * pt, 1), [round(100 * float(q), 1) for q in np.percentile(b, [2.5, 97.5])]
def eye(fs, role=None):
    a = np.array([hn(r["label"] if role is None else r["label"][:1] if role == "driver" else r["label"][1:]) for f in fs for r in by[f]]).sum(0); return 1 - a[1] / a[0]
def ai(fs, role=None):
    a = np.array([ai_count(v, role) for f in fs for v in out[f]]).sum(0); return 1 - a[1] / a[0]

# T1
for role in (None, "driver", "passenger"):
    e, t = rate_ci(lambda fs: eye(fs, role)), rate_ci(lambda fs: ai(fs, role)); d = rate_ci(lambda fs: ai(fs, role) - eye(fs, role))
    res[f"rate_{role or 'all'}"] = dict(eye=e[0], eye_ci=e[1], tool=t[0], tool_ci=t[1], error=d[0], error_ci=d[1])
res["T1"] = dict(error=res["rate_all"]["error"], passed=abs(res["rate_all"]["error"]) <= 5)
res["found"] = dict(ridden=sum(r["label"] != "-" for r in lab), ridden_found=sum(r["label"] != "-" and r["i"] in match for r in lab), vehicles_reported=sum(map(len, out.values())), people_reported=sum(len(v["people"]) for o in out.values() for v in o))

res["T6"] = dict(error=res["rate_passenger"]["error"], passed=abs(res["rate_passenger"]["error"]) <= 10)

# T2
S = [r for r in lab if r["label"] in ("H", "N")]
def say(r, line=NO_HELMET_LINE):
    v = match.get(r["i"])
    if not v or not v["people"] or v["p_ridden"] < .5: return None  # not found, or "nobody is riding"
    p = next(p for p in v["people"] if p["main"])
    return "N" if p["p_no"] > line else "H"
G = {r["i"]: say(r) for r in S}
def ba(R):
    a = [G[r["i"]] == "N" for r in R if r["label"] == "N"]; b = [G[r["i"]] == "H" for r in R if r["label"] == "H"]
    return (np.mean(a), np.mean(b)) if a and b else (np.nan, np.nan)
a, b = ba(S); sf = {f: [r for r in S if r["frame"] == f] for f in frames}
bs = [np.mean(ba([r for f in rng.choice(frames, len(frames)) for r in sf[f]])) for _ in range(1000)]
res["T2"] = dict(riders=len(S), bare=sum(r["label"] == "N" for r in S), finds_bare=round(100*a, 1), passes_helmet=round(100*b, 1), balanced=round(50*(a+b), 1),
                 ci=[round(100 * float(q), 1) for q in np.nanpercentile(bs, [2.5, 97.5])], missed=sum(v is None for v in G.values()), passed=bool((a+b)/2 >= .85))
G0 = G; G = {r["i"]: say(r, .5) for r in S}; res["T2"]["for_information_line_at_half"] = [round(100 * float(x), 1) for x in ba(S)]; G = G0
h = lambda r: r["box"][3]; cut = np.median([h(r) for r in S])
res["by_size"] = {n: [round(100 * float(x), 1) for x in ba([r for r in S if c(h(r))])] for n, c in (("smaller half", lambda x: x < cut), ("bigger half", lambda x: x >= cut))}

# T3 to T5: units are matched vehicles; the truth is their eye labels
U = [(r["frame"], ai_count(match[r["i"]]), hn(r["label"])) for r in lab if r["i"] in match]
UF = np.array([u[0] for u in U]); UA = np.array([u[1] for u in U]); UH = np.array([u[2] for u in U], float)
truth = 1 - UH[:, 1].sum() / UH[:, 0].sum(); res["units"] = dict(vehicles=len(U), truth=round(100*truth, 1))
def survey(F, A, H, m):
    w = check_weights(A); k = set(np.argsort(rng.exponential(size=len(F)) / w)[:m].tolist())  # the same picking rule as the app
    return wearing_rate(F, A, [tuple(H[i]) if i in k else None for i in range(len(F))], weights=w)
e, hit, hand = [], 0, []
for _ in range(runs):
    r = survey(UF, UA, UH, 100); e.append(100 * abs(r.rate - truth)); hit += r.low <= truth <= r.high
    k = rng.choice(len(U), 100, replace=False); hand.append(100 * abs(1 - UH[k, 1].sum() / UH[k, 0].sum() - truth))
res["T3"] = dict(middle_error=round(float(np.median(e)), 2), worst_tenth=round(float(np.percentile(e, 90)), 2), holds_truth=round(100*hit/runs, 1), hand_only_middle_error=round(float(np.median(hand)), 2),
                 passed=bool(np.median(e) <= 3 and hit / runs >= .9))
idx = {f: np.where(UF == f)[0] for f in set(UF)}; fl = sorted(idx)
def draw(drop=0.0):
    ii, ff = [], []
    for n, f in enumerate(rng.choice(fl, len(fl))):
        for i in idx[f]:
            if UH[i, 1] and rng.random() < drop: continue
            ii.append(i); ff.append(n)
    ii = np.array(ii); return survey(np.array(ff), UA[ii], UH[ii], 100), 1 - UH[ii, 1].sum() / UH[ii, 0].sum()
v0 = [compare(draw()[0], draw()[0])["verdict"] for _ in range(runs)]
wrong = np.mean([x != "too small to tell" for x in v0]); res["T4"] = dict(false_alarms=round(100 * float(wrong), 1), passed=bool(wrong <= .075))
# vehicles with a bare head are dropped so the true rate goes up about 15 points
def rate_if(d):
    k = np.where(UH[:, 1] > 0, 1 - d, 1.0); return 1 - (UH[:, 1] * k).sum() / (UH[:, 0] * k).sum()
drop = min(np.linspace(0, 1, 201), key=lambda d: abs(rate_if(d) - truth - .15))
P = [(draw(), draw(drop)) for _ in range(runs)]; v1 = [compare(x[0], y[0])["verdict"] for x, y in P]
res["T5"] = dict(true_rise=round(100 * float(np.mean([y[1] - x[1] for x, y in P])), 1), seen=round(100 * v1.count("rose") / runs, 1), called_fall=round(100 * v1.count("fell") / runs, 1), passed=bool(v1.count("rose") / runs >= .8))

# Reported only: eight pretend places of 20 frames each; does the plan name the two with the most bare heads?
ok = 0; ov = 0
for _ in range(200):
    fs = rng.permutation(fl); pl, tr = [], []
    for j, c in enumerate(np.array_split(fs, 8)):
        i = np.concatenate([idx[f] for f in c]); r = survey(UF[i], UA[i], UH[i], 30); fw = float(UH[i, 0].sum()); pl.append(dict(name=j, rate=r, flow=fw)); tr.append(UH[i, 1].sum())
    o = [x["name"] for x in plan(pl, 2, draws=500)[:2]]; best = set(np.argsort(tr)[-2:]); ov += len(best & set(o)) / 2; ok += int(np.argmax(tr)) in o
res["plan"] = dict(worst_place_in_top_two=round(100 * ok / 200, 1), overlap_top_two=round(100 * ov / 200, 1))
s = json.dumps(res, indent=1, default=lambda x: x.item()); open("data/test3_results.json", "w").write(s); print(s)
