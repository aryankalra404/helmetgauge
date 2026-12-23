"""How much do facts from following (stood still, seen briefly, never a sure find) say about "is this one rider passing by"?
Fits the numbers FACTS in track.py on clips the rider model was not trained on. usage: 29_real_riders.py WATCHED_FOLDER [PLACES TO FIT ON]"""
import importlib, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from helmetgauge.riders import together
S = importlib.import_module("25_score_video"); D = S.load("practice", sys.argv[1]); S.judged(D); on = sys.argv[2] if len(sys.argv) > 2 else ""
X, y, pl = [], [], []; names = ("still_long", "still_short", "brief", "unsure")
for d in D:
    for i, (r, g) in enumerate(zip(d["R"], d["near"])):
        p = np.clip(together(r["z"], S.FIT)["ridden"], .001, .999); X.append([np.log(p / (1 - p))] + [float(r["facts"][n]) for n in names]); y.append(i in d["one"] and g in d["big"]); pl.append(d["place"])
X, y, pl = np.array(X), np.array(y), np.array(pl); fit = np.array([p.startswith(on) for p in pl]); m = LogisticRegression(C=10).fit(X[fit], y[fit])
print(dict(zip(("ridden",) + names, m.coef_[0].round(2))), "start", m.intercept_.round(2))
for p in sorted(set(pl)): q = pl == p; print(p, "labelled", y[q].sum(), "model alone", (1 / (1 + np.exp(-X[q, 0]))).sum().round(1), "with facts", m.predict_proba(X[q])[:, 1].sum().round(1))
