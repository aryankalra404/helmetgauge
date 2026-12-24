"""Round 10: put wrong guessed labels right. The teacher (86) marks heads where it disagrees with the old guess; those are read by eye here. Training pictures only.
usage: 89_fix_labels.py sheets          -> local/capr/f1_*.jpg: guess says helmet, teacher says no helmet (surest first), and f2: riders of the new photos (training part), most covered-looking first
       89_fix_labels.py write           -> reads local/capr/ans_f1.txt and ans_f2.txt, writes data/cover_labels2.json"""
import importlib, json, os, sys
import numpy as np
D = "local/capr/"; S78 = importlib.import_module("78_find_covers"); S87 = importlib.import_module("87_cover_test2")
def guessed():
    """Every guessed picture with the teacher's answer: (row, seat, guess, teacher). Only heads that could be read."""
    A = json.load(open(D + "ans_big.json")); out = []
    for n in ("more", "more3", "night_guess"):
        for r in json.load(open(f"local/crops/{n}.json")):
            s, a = r["soft"], A[r["who"] + "|" + r["file"]]
            if s[0] * s[5] > .4: out.append((r, 0, s[3], a[0]))
            if s[0] * s[1] * s[6] > .4: out.append((r, 1, s[4], a[1]))
    return out
def read_before():
    return {r["who"] for f in ("cover_labels", "cap_labels") for r in json.load(open(f"data/{f}.json"))} | set(json.load(open("data/night_fixes.json")))
if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        old, best = read_before(), {}
        for r, q, g, t in guessed():
            if g < .5 and t > .5 and r["who"] not in old and r["h"] >= 130: best[r["who"]] = max(best.get(r["who"], (0, None)), (t, r["file"]), key=lambda v: v[0]); best[r["who"]] += (r,) if len(best[r["who"]]) == 2 else ()
        L = sorted(best.values(), key=lambda v: -v[0]); print(len(L), "to read"); L = L[:int(sys.argv[2])]
        S78.sheet([dict(v[2], file=f"../crops/{v[2]['src']}/{v[2]['file']}") for v in L], D, "f1")
        R = S87.riders(); A = json.load(open(D + "ans_big.json")); rank = [w for w, _ in json.load(open(D + "new_train_rank.json"))]; n = len(rank); p = {w: i for i, w in enumerate(rank)}
        W = sorted(rank, key=lambda w: p[w])[:int(sys.argv[3])]; S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in W], D, "f2")
    else:
        out = [dict(q, sheet=n) for n in ("f1", "f2") if os.path.exists(f"{D}ans_{n}.txt") for q in S87.read(n)]; json.dump(out, open("data/cover_labels2.json", "w"), indent=0); H = [q[w] + "*" * (w in q["cover"]) for q in out for w in ("driver", "behind")]; print(len(out), "two-wheelers", {k: H.count(k) for k in ("N*", "N", "H")})
