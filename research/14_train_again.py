"""Round 2 training. Uses training frames and the used-up first test, never the new test frames.
Four small models: no helmet, readable, ridden, second rider. Chances are set on the first test's frames only,
because those are a plain random sample. Everything printed is held out by frame, but it is still a training score.
Writes src/helmetgauge/weights.npz and, for the record, data/train_two_labels.json"""
import glob, json, os, pickle, sys, warnings
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score as auc
from sklearn.model_selection import GroupKFold
from helmetgauge.vision import _iou, ai_count
warnings.filterwarnings("ignore")

V, veh, head = [], {}, {}
for g in sorted(glob.glob("local/found2/*.pkl")):
    d = pickle.load(open(g, "rb")); V += d["v"]
    for t, z in d["veh"].items(): veh.setdefault(t, []).append(z)
    for t, z in d["head"].items(): head.setdefault(t, []).append(z)
veh, head = ({t: np.concatenate([a for a in z if len(a)]) for t, z in q.items()} for q in (veh, head))
part, frame = np.array([p for p, _, _ in V]), np.array([f for _, f, _ in V]); P = [(i, k) for i, (_, _, v) in enumerate(V) for k in range(len(v.people))]
at = {q: n for n, q in enumerate(P)}; assert len(V) == len(veh["veh"]) and len(P) == len(head["dino"])

# labels: one word per vehicle, driver first, "-" = nobody riding
lab = {}
where = {}
for i, f in enumerate(frame): where.setdefault(f, []).append(i)
def match(f, box, name):
    c = [(_iou(box, V[i][2].box), i) for i in where.get(f, []) if i not in lab]
    if c and max(c)[0] >= .5: lab[max(c)[1]] = name
for r in json.load(open("data/test2_labels.json")): match(r["frame"], r["box"], r["label"])
for r in pickle.load(open("local/dev_matched.pkl", "rb"))[1]: match(r["frame"], r["box"], r["label"])
n_old = len(lab)
if os.path.exists("local/two_labels.txt"):
    pick = json.load(open("local/two_pick.json")); T = dict(x.split() for l in open("local/two_labels.txt") for x in l.split(";") if x.strip())
    rec = [dict(frame=p["frame"], box=[round(b, 1) for b in p["box"]], label=T[str(p["n"])]) for p in pick if str(p["n"]) in T]  # numbers without a label could not be judged
    json.dump(rec, open("data/train_two_labels.json", "w"), indent=0)
    for r in rec: match(r["frame"], r["box"], r["label"])
# vehicles in the first test that no label covers are boxes drawn twice or parked bikes the first finder missed: nobody labelled them, leave them out
I = np.array(sorted(lab)); L = np.array([lab[i] for i in I]); n = np.array([len(l.replace("-", "")) for l in L]); print("vehicles with labels", len(I), "of them new", len(I) - n_old, "| two-up", (n > 1).sum())

# heads: (row in P, label)
H = {}
for i, l in zip(I, L):
    v = V[i][2]
    if l == "-" or not v.people: continue
    if len(l) == 1: H[at[i, next(k for k, p in enumerate(v.people) if p.main)]] = l
    elif len(v.people) > 1: H[at[i, 0]], H[at[i, 1]] = l[0], l[1]
sel = {}
for q in (0, 1): sel.update(pickle.load(open(f"local/found/train2_{q}.pkl", "rb")))
moved = 0
for r in json.load(open("data/train_head_labels.json")):  # head labels made with the first finder: carry over by place
    f, a, b = r["key"].split("|"); h0 = sel[f][0][int(a)].people[int(b)].head
    c = [(np.hypot(h0[0] - p.head[0], h0[1] - p.head[1]) / h0[2], at[i, k]) for i in where.get(f, []) for k, p in enumerate(V[i][2].people)]
    if c and min(c)[0] < .3 and min(c)[1] not in H: H[min(c)[1]] = r["label"]; moved += 1
extra = set()
if os.path.exists("local/unsure_labels.txt") and "--no-extra" not in sys.argv:  # heads the model was unsure about (13_pick_unsure_heads.py); only clear answers were written down
    pick = {p["n"]: p for p in json.load(open("local/unsure_pick.json"))}; rec = []
    U = [(int(x), l[0]) for l in open("local/unsure_labels.txt") for x in l.split()[1:]]; assert len({x for x, _ in U}) == len(U), "a head has two labels"
    for x, l in U:
        f, h = pick[x]["frame"], pick[x]["head"]; rec.append(dict(frame=f, head=[round(float(z), 1) for z in h], label=l))
        q = min((np.hypot(h[0] - p.head[0], h[1] - p.head[1]), at[i, k]) for i in where[f] for k, p in enumerate(V[i][2].people)); assert q[0] < 1 and part[P[q[1]][0]] == "train"
        if q[1] not in H: H[q[1]] = l; extra.add(q[1])
    json.dump(rec, open("data/train_unsure_heads.json", "w"), indent=0)
hi = np.array(sorted(H)); hy = np.array([H[k] for k in hi]); hv = np.array([P[k][0] for k in hi]); hf = frame[hv]; hr = part[hv] == "test1"
print("heads", len(hi), "of them picked as unsure", len(extra), {k: int((hy == k).sum()) for k in "HNU"}, "carried over", moved, "| random part", {k: int(((hy == k) & hr).sum()) for k in "HNU"})

def linear(F, tags, y, C):
    """One straight-line model per picture model, trained on pictures and mirror images."""
    def train(tr):
        W = {}
        for t in tags:
            M = np.r_[F[t][tr], F[t + "_flip"][tr]]; mu, sd = M.mean(0), M.std(0) + 1e-6
            m = LogisticRegression(C=C[t], class_weight="balanced", max_iter=400).fit((M - mu) / sd, np.r_[y[tr], y[tr]])
            w, b = m.coef_[0], m.intercept_[0]; W[t] = (w, b, mu, sd, (((F[t][tr] - mu) / sd) @ w + b).std())
        return W
    score = lambda W, te: sum(sum(((F[t + x][te] - m) / s) @ w + b for x in ("", "_flip")) / 2 / u for t, (w, b, m, s, u) in W.items())
    return train, score
def held(train, score, rows, g, k=5):
    s = np.zeros(len(g))
    for a, b in GroupKFold(k).split(s, groups=g): s[b] = score(train(np.intersect1d(a, rows)), b)
    return s
sig = lambda t: 1 / (1 + np.exp(-t))
save = {}
def keep(what, W, coef):
    for t in W:
        for k, z in zip(("w", "b", "mu", "sd", "unit"), W[t]): save[f"{what}_{t}_{k}"] = np.float32(z)
    save[f"{what}_platt"] = np.float32(coef)
def platt(S, y):
    m = LogisticRegression(C=1e3).fit(S, y); c = [*m.coef_[0], m.intercept_[0]]; return c, lambda X: sig(X @ m.coef_[0] + m.intercept_[0])

HF = {t: z[hi] for t, z in head.items()}; allH = np.array([j for j, k in enumerate(hi) if k not in extra]); R = np.where(hy != "U")[0]; both = ("dino", "clip")
def show(m, s, rows, y):
    a, b = (s[rows] > .5)[y[rows]].mean(), (s[rows] <= .5)[~y[rows]].mean(); print("  %-26s finds %.3f passes %.3f balanced %.3f AUC %.3f (n=%d/%d)" % (m, a, b, (a + b) / 2, auc(y[rows], s[rows]), y[rows].sum(), len(rows)))
isN, isR = hy == "N", hy != "U"; best = {}
for what, y, rows, grid in (("no", isN, R, [(1e-3, 1e-2), (1e-2, 1e-2)]), ("read", isR, allH, [(1e-4, 1e-4), (1e-3, 1e-3)])):
    for cd, cc in grid:
        tr, sc = linear(HF, both, y, dict(dino=cd, clip=cc)); s = held(tr, sc, rows, hf); rr = np.intersect1d(rows, np.where(hr)[0]); c, f = platt(s[rr][:, None], y[rr]); p = f(s[:, None]); raw = s
        ll = -np.mean(np.log(np.where(y[rr], p[rr], 1 - p[rr]).clip(1e-6))); print(what, cd, cc, "loss %.4f" % ll); show("random part", p, rr, y)
        if what not in best or ll < best[what][0]: best[what] = (ll, (cd, cc), p, c, raw)
    cd, cc = best[what][1]; keep(what, linear(HF, both, y, dict(dino=cd, clip=cc))[0](rows), best[what][3])
# passengers go without a helmet more often than drivers, so the same score means something else for them
behind = np.array([P[h][1] == 1 and P[h][0] in lab and len(lab[P[h][0]].replace("-", "")) > 1 for h in hi]); raw = best["no"][4]
dr, pa = np.array([k for k in R if hr[k] and not behind[k]]), np.array([k for k in R if behind[k]])
(cd, fd), (cp, fp) = platt(raw[dr][:, None], isN[dr]), platt(raw[pa][:, None], isN[pa]); print("drivers"); show("held out", fd(raw[:, None]), dr, isN); print("passengers"); show("held out", fp(raw[:, None]), pa, isN)
save["no_platt"], save["no_platt_passenger"] = np.float32(cd), np.float32(cp)
mixed = [(k, k + 1) for k in range(len(hi) - 1) if hv[k] == hv[k + 1] and {hy[k], hy[k + 1]} == {"H", "N"}]
print("mixed pairs: the bare one scores higher in %d of %d (checks who is driver and who is passenger)" % (sum((best["no"][2][a] > best["no"][2][b]) == (hy[a] == "N") for a, b in mixed), len(mixed)))

VF = {t: z[I] for t, z in veh.items()}; CL = np.array([V[i][2].clues for i in I]); vf = frame[I]; vr = part[I] == "test1"; allV = np.arange(len(I)); has = np.array([len(V[i][2].people) for i in I])
VF = {"dino": VF["veh"], "dino_flip": VF["veh_flip"]}
tr, sc = linear(VF, ("dino",), n > 0, dict(dino=1e-3)); s = held(tr, sc, allV, vf); rr = np.where(vr)[0]; c, f = platt(s[rr][:, None], n[rr] > 0); ridden = f(s[:, None]); print("ridden"); show("random part", ridden, rr, n > 0); keep("ridden", tr(allV), c)
two = n > 1; rows = np.where((n > 0) & (has > 1))[0]
def forest(a): return RandomForestClassifier(300, min_samples_leaf=5, random_state=0, n_jobs=4).fit(CL[a], two[a])
lo = lambda q: np.log(np.clip(q, .02, .98) / (1 - np.clip(q, .02, .98)))
tr, sc = linear(VF, ("dino",), two, dict(dino=1e-3)); s1 = held(tr, sc, rows, vf); s2 = held(forest, lambda m, b: lo(m.predict_proba(CL[b])[:, 1]), rows, vf); S = np.c_[s1, s2]
rr = rows[vr[rows]]; c, f = platt(S[rr], two[rr]); ptwo = f(S); print("second rider"); show("random part", ptwo, rr, two); keep("two", tr(rows), c)
M = forest(rows); ts = [e.tree_ for e in M.estimators_]; off = np.cumsum([0] + [t.node_count for t in ts[:-1]])
save.update(forest_root=np.int32(off), forest_feature=np.int16(np.concatenate([t.feature for t in ts])), forest_cut=np.float32(np.concatenate([t.threshold for t in ts])),
            forest_left=np.int32(np.concatenate([np.where(t.children_left < 0, -1, t.children_left + o) for t, o in zip(ts, off)])),
            forest_right=np.int32(np.concatenate([np.where(t.children_right < 0, -1, t.children_right + o) for t, o in zip(ts, off)])),
            forest_value=np.float32(np.concatenate([t.value[:, 0, 1] / t.value[:, 0].sum(1) for t in ts])))
np.savez_compressed("src/helmetgauge/weights.npz", **save)

# whole count on the first test's frames with held-out chances (a training check, never to be quoted as a result)
pr = {k: best["read"][2][j] for j, k in enumerate(hi)}
from helmetgauge.vision import HeadModel, to_json
Z = HeadModel("src/helmetgauge/weights.npz"); an, ab, ar = Z.score(head, "no"), Z.score(head, "no", coef="no_platt_passenger"), Z.score(head, "read")
hd, hb, dev = {k: fd(raw[:, None])[j] for j, k in enumerate(hi)}, {k: fp(raw[:, None])[j] for j, k in enumerate(hi)}, {}
tot, eye = np.zeros((3, 2)), np.zeros((3, 2)); hn = lambda l: np.array([l.count("H") + l.count("N"), l.count("N")])
for j in np.where(vr)[0]:
    v = V[I[j]][2]; v.p_ridden, v.p_two = ridden[j], ptwo[j]
    for k, p in enumerate(v.people): q = at[I[j], k]; p.p_no, p.p_no_behind, p.p_read = hd.get(q, an[q]), hb.get(q, ab[q]), pr.get(q, ar[q])
    for a, role in enumerate((None, "driver", "passenger")): tot[a] += ai_count(v, role)
    dev.setdefault(frame[I[j]], []).extend(to_json([v]))
    l = L[j].replace("-", ""); eye += [hn(l), hn(l[:1]), hn(l[1:])]
for a, r in enumerate(("everyone", "drivers", "passengers")): print("%-11s wearing: eye %.1f%% of %d, tool %.1f%% of %.0f" % (r, 100 - 100 * eye[a, 1] / eye[a, 0], eye[a, 0], 100 - 100 * tot[a, 1] / tot[a, 0], tot[a, 0]))
json.dump(dev, open("local/dev_predictions.json", "w"))
