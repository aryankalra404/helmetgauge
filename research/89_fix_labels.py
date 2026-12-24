"""Round 10: put wrong guessed labels right. The teacher (86) marks heads where it disagrees with the old guess; those are read by eye here. Training pictures only.
usage: 89_fix_labels.py sheets          -> local/capr/f1_*.jpg: guess says helmet, teacher says no helmet (surest first), and f2: riders of the new photos (training part), most covered-looking first
       89_fix_labels.py more N M K      -> second batch: f3 = the next N of f1; f4 = M new training riders where the app's model says helmet and the teacher says no helmet; f5 = the next K of f2
       89_fix_labels.py write           -> reads local/capr/ans_f1.txt to ans_f5.txt, writes data/cover_labels2.json"""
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
    if sys.argv[1] in ("sheets", "more"):
        old, best = read_before(), {}
        for r, q, g, t in guessed():
            if g < .5 and t > .5 and r["who"] not in old and r["h"] >= 130: best[r["who"]] = max(best.get(r["who"], (0, None)), (t, r["file"]), key=lambda v: v[0]); best[r["who"]] += (r,) if len(best[r["who"]]) == 2 else ()
        L = sorted(best.values(), key=lambda v: -v[0]); print(len(L), "to read"); more = sys.argv[1] == "more"; n1 = int(sys.argv[2])
        if more: k = {json.load(open(D + "f1.json"))[-1]}; a = next(i for i, v in enumerate(L) if v[2]["who"] in k) + 1; print("starts at", a); L = L[a:]
        L = L[:n1]; S78.sheet([dict(v[2], file=f"../crops/{v[2]['src']}/{v[2]['file']}") for v in L], D, "f3" if more else "f1")
        R = S87.riders(); A = json.load(open(D + "ans_big.json")); rank = [w for w, _ in json.load(open(D + "new_train_rank.json"))]; n = len(rank); p = {w: i for i, w in enumerate(rank)}
        if more:
            seen = set(json.load(open(D + "f2.json"))); S82 = importlib.import_module("82_choose_caps"); C = [R[w] for w in rank if w not in seen and R[w]["h"] >= 130]; P = S82.heads("final2", C); V = []
            for r, q in zip(C, P):
                t = A.get(r["who"] + "|" + r["file"])
                if t and q["ridden"] > .5: V += [(t[0] - q["no_driver"], r["who"])] + ([(t[1] - q["no_behind"], r["who"])] if q["two"] > .5 else [])
            b = {}; [b.__setitem__(w, max(b.get(w, -9), v)) for v, w in V]; W = sorted(b, key=lambda w: -b[w])[:int(sys.argv[3])]; print("model and teacher apart by", round(b[W[0]], 2), "to", round(b[W[-1]], 2)); S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in W], D, "f4")
            W = [w for w in rank if w not in seen | set(W)][:int(sys.argv[4])]; S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in W], D, "f5"); sys.exit()
        W = sorted(rank, key=lambda w: p[w])[:int(sys.argv[3])]; S78.sheet([dict(R[w], file="../crops/new/" + R[w]["file"]) for w in W], D, "f2")
    else:
        out = [dict(q, sheet=n) for n in ("f1", "f2", "f3", "f4", "f5") if os.path.exists(f"{D}ans_{n}.txt") for q in S87.read(n)]; json.dump(out, open("data/cover_labels2.json", "w"), indent=0); H = [q[w] + "*" * (w in q["cover"]) for q in out for w in ("driver", "behind")]; print(len(out), "two-wheelers", {k: H.count(k) for k in ("N*", "N", "H")})
