"""For training only: a small sorter on SigLIP 2 features, taught with the caps and turbans already read by eye, finds more of them among the training pictures. usage: 79_mine_covers.py HOW_MANY -> local/capr/mine_N.jpg, mine.json"""
import importlib, json, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
S78 = importlib.import_module("78_find_covers"); eye = {r["who"]: r["driver"] for r in json.load(open("data/cap_labels.json"))}; n = int(sys.argv[1]); C = {r["who"]: r for r in json.load(open("data/cover_labels.json"))}; eye |= {w: "N" if r["cover"] else "H" for w, r in C.items()}; again = sys.argv[2:] == ["again"]; F = "mine2" if again else "mine"; seen = set(json.load(open("local/capr/mine.json"))) if again else set()  # in the second look: only the learned order, nothing seen before
g = np.random.default_rng(1)
R = [r for r in json.load(open("local/crops/more_boxes.json")) if r["h"] >= 140]; q = np.load("local/capr/more.npz"); E, zero = q["emb"].astype(np.float32), q["score"]
pos = [i for i, r in enumerate(R) if eye.get(r["who"]) == "N"]; helm = [i for i, r in enumerate(R) if eye.get(r["who"]) == "H"]; rest = g.choice([i for i, r in enumerate(R) if r["who"] not in eye], 4000, replace=False)
X = np.concatenate([E[pos], E[helm], E[rest]]); y = np.r_[np.ones(len(pos)), np.zeros(len(helm) + len(rest))]; c = LogisticRegression(C=10, max_iter=2000, class_weight="balanced").fit(X, y); s = c.decision_function(E)
new = [i for i, r in enumerate(R) if r["who"] not in eye and r["who"] not in seen]; k = 0 if again else n // 2; a = sorted(new, key=lambda i: -zero[i])[:k]; b = [i for i in sorted(new, key=lambda i: -s[i]) if i not in set(a)][:n - k]
print("caps known:", len(pos), "| in the zero-shot half:", len(a), "learned half:", len(b)); S78.sheet([R[i] | dict(file=R[i]["file"]) for i in a + b], "local/crops/more/", F)
