"""Train the head classifiers and compare a few settings by cross-validation. TRAINING FRAMES ONLY.
Writes src/helmetgauge/weights.npz and local/cv.npz (held-out score for every training head)."""
import json, pickle, sys, warnings
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
warnings.filterwarnings("ignore")

lab = "".join(open("local/head_labels.txt").read().split())
pick = json.load(open("local/head_pick.json")); assert len(lab) == len(pick) == 840
json.dump([dict(key=p["key"], random=p["random"], label=l) for p, l in zip(pick, lab)], open("data/train_head_labels.json", "w"), indent=0)
L = {p["key"]: l for p, l in zip(pick, lab)}; R = {p["key"]: p["random"] for p in pick}
K, F = [], {}
for q in (0, 1):
    z = np.load(f"local/found/train2_{q}_f.npz"); K += z["keys"].tolist()
    for t in z.files:
        if t != "keys": F.setdefault(t, []).append(z[t])
F = {t: np.concatenate(v) for t, v in F.items()}; pos = {k: i for i, k in enumerate(K)}
ks = list(L); ix = np.array([pos[k] for k in ks])
X = {t: F[t][ix] for t in F}; y = np.array([L[k] for k in ks]); g = [k.split("|")[0] for k in ks]; rnd = np.array([R[k] for k in ks])
# first-study TRAIN labels (never its test set): vehicles where every person has the same label
out, _, _ = pickle.load(open("local/old/w/heads_train.pkl", "rb"))
A, B = np.load("local/old/w/f2_train_dinob.npz"), np.load("local/old/w/f2_train_clip.npz")
oi, oy, og = [], [], []
for r in out:
    l = r["lab"]
    if "U" in l or len(set(l)) > 1 or r["fb"]: continue
    for p in r["p"][:len(l)]: oi.append(p[2]); oy.append(l[0]); og.append(r["img"])
for t, z, k in (("dino", A, "w"), ("clip", B, "t")):
    X[t] = np.concatenate([X[t], z[k][oi]]); X[t + "_flip"] = np.concatenate([X[t + "_flip"], z[k + "f"][oi]])
y = np.concatenate([y, oy]); g = np.array(g + og); rnd = np.concatenate([rnd, np.zeros(len(oi), bool)]); new = np.arange(len(y)) < len(ks)
print("heads", len(y), {k: int((y == k).sum()) for k in "HNU"}, "| random part", {k: int(((y == k) & rnd).sum()) for k in "HNU"})

def fit(M, yy, C):
    mu, sd = M.mean(0), M.std(0) + 1e-6
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=400).fit((M - mu) / sd, yy)
    return m.coef_[0], m.intercept_[0], mu, sd

def run(what, rows, yy, Cs, save=None):
    """Two models (DINOv2, CLIP), each trained on pictures and their mirror images, then averaged."""
    s, W = np.zeros(len(y)), {}
    def train(tr):
        P = {}
        for t in ("dino", "clip"):
            w, b, mu, sd = fit(np.concatenate([X[t][tr], X[t + "_flip"][tr]]), np.concatenate([yy[tr], yy[tr]]), Cs[t])
            P[t] = (w, b, mu, sd, (((X[t][tr] - mu) / sd) @ w + b).std())
        return P
    def score(P, te): return sum(sum(((X[t + f][te] - P[t][2]) / P[t][3]) @ P[t][0] + P[t][1] for f in ("", "_flip")) / 2 / P[t][4] for t in P)
    allrows = np.arange(len(y))
    for a, b in GroupKFold(5).split(allrows, groups=g):
        tr = np.intersect1d(a, rows); s[b] = score(train(tr), b)
    if save is not None:
        P = train(rows)
        rr = rows[rnd[rows]]  # held-out scores of the RANDOM heads only, so chances match real traffic
        c = LogisticRegression(C=1e3).fit(s[rr][:, None], yy[rr])
        for t in P:
            for n, v in zip(("w", "b", "mu", "sd", "unit"), P[t]): save[f"{what}_{t}_{n}"] = np.float32(v)
        save[f"{what}_platt"] = np.float32([c.coef_[0, 0], c.intercept_[0]])
    return s

read, isN, isR = np.where(y != "U")[0], y == "N", y != "U"
def report(s, rows, yy, m):
    q = s > 0; a = q[rows][yy[rows]].mean(); b = (~q[rows][~yy[rows]]).mean(); print("  %-34s finds %.3f passes %.3f balanced %.3f (n=%d/%d)" % (m, a, b, (a + b) / 2, yy[rows].sum(), len(rows)))
mode = sys.argv[1] if len(sys.argv) > 1 else "final"
if mode == "compare":
    for cd, cc in ((1e-4, 1e-2), (1e-4, 1e-3), (1e-3, 1e-3), (1e-3, 1e-2)):
        s = run("no", read, isN, dict(dino=cd, clip=cc)); print("no-helmet C", cd, cc)
        report(s, read, isN, "all"); report(s, read[rnd[read]], isN, "random part")
    for c in (1e-4, 1e-3):
        s = run("read", np.where(new)[0], isR, dict(dino=c, clip=c)); print("readable C", c); report(s, np.where(new)[0], isR, "new heads"); report(s, np.where(rnd)[0], isR, "random part")
else:
    save = {}; CN, CR = json.loads(sys.argv[2]) if len(sys.argv) > 2 else [[1e-3, 1e-2], [1e-4, 1e-4]]
    s = run("no", read, isN, dict(dino=CN[0], clip=CN[1]), save); report(s, read[rnd[read]], isN, "random part")
    r = run("read", np.where(new)[0], isR, dict(dino=CR[0], clip=CR[1]), save); report(r, np.where(rnd)[0], isR, "readable, random part")
    np.savez_compressed("src/helmetgauge/weights.npz", **save)
    np.savez("local/cv.npz", no=s, read=r, y=y, rnd=rnd, g=g)
