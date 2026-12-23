"""Round 4: can the tool see a rise? Scores the unseen Myanmar clips once, by the marks in docs/TEST-PLAN.md. -> data/rise_test_results.json"""
import importlib, json, os, sys
import numpy as np
from rises import draw, many, ready, video
from helmetgauge import stats as S
FOLDER = "local/myanmar/test_rise"
def halves(U, runs=200):
    """Real time passing: each place's earlier clips against its later ones. Does the range for the change hold the labelled change?"""
    F, A, H = U; out = {}
    for p in sorted({f.rsplit("_", 1)[0] for f in F}):
        i = np.array([f.rsplit("_", 1)[0] == p for f in F]); D = ready(F[i], A[i], H[i]); c = sorted(D[4], key=lambda f: int(f.rsplit("_", 1)[1])); two = c[:len(c) // 2], c[len(c) // 2:]
        t = [1 - H[np.isin(F, x), 1].sum() / H[np.isin(F, x), 0].sum() for x in two]; ok = wrong = 0
        for s in range(runs):
            rng = np.random.default_rng(s); b, a = (draw(rng, D, "new", 100, fixed=x) for x in two); r = S.compare(b, a); ok += r["low"] <= t[1] - t[0] <= r["high"]; wrong += r["verdict"] == ("fell" if t[1] > t[0] else "rose")
        out[p] = dict(clips=len(c), vehicles=int(i.sum()), before=100 * t[0], after=100 * t[1], holds=100 * ok / runs, wrong_way=100 * wrong / runs)
    return out
if __name__ == "__main__":
    u = video(FOLDER); U = np.array([x[0] for x in u]), np.array([x[1] for x in u], float), np.array([x[2] for x in u], float)
    out = dict(clips=len(set(U[0])), vehicles=len(U[0]), people=int(U[2][:, 0].sum()), wearing=100 - 100 * U[2][:, 1].sum() / U[2][:, 0].sum()); print(out)
    for r in ("alike", "older", "new"): out[r] = many(U, r, 100, 120); print(r, out[r], flush=True)
    out["new, 150 checks"] = many(U, "new", 150, 120); print("150", out["new, 150 checks"])
    out["halves"] = halves(U); P = np.array([f.rsplit("_", 1)[0] for f in U[0]]); out["one place"] = {}
    for p in sorted(set(P)):  # reported, no mark
        i = P == p; out["one place"][p] = many(tuple(x[i] for x in U), "new", 100, 120, 320); print("one place", p, out["one place"][p], flush=True)
    for p, x in out["halves"].items(): print(p, x)
    V = importlib.import_module("25_score_video"); D = V.load("test", FOLDER); V.judged(D); out["video marks again"] = V.score(D)
    json.dump(out, open("data/rise_test_results.json", "w"), indent=1)
