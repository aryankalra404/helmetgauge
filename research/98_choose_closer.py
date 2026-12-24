"""Round 10, fourth set: choose between the copies of 95 and 97, alone or two together. Practice pictures only, the same ones and the same rule as 82 --ten --clean.
Two together: their log-odds for "no helmet" are averaged, everything else comes from the first.
Rule, fixed before 97 had finished: helmets and the earlier pictures not more than 1 point below the old model, then the most covered heads; within half a point, fewer models.
usage: 98_choose_closer.py -> local/pass/caps_choice11.json"""
import importlib, json, re
import numpy as np
from PIL import Image
S = importlib.import_module("82_choose_caps"); from helmetgauge.riders import RiderModel, together
src = open("research/82_choose_caps.py").read(); a, b = src.index('    A = [m for f in ("more"'), src.index('    print("kept out:"')
ten = clean = True; import os, zlib; J = lambda f: json.load(open(f"local/crops/{f}.json")); F46 = S.F46; C = F46.covers()
exec("\n".join(l[4:] for l in src[a:b].splitlines()))  # exactly the practice pictures of 82: A, E and their known heads la, le
def raw(name):
    m = RiderModel(f"local/rider/{name}.safetensors"); return m.fit, [np.concatenate([m([(Image.open(f"local/crops/{r['src']}/{r['file']}").convert("RGB"), r["box"]) for r in R[k:k + 128]]) for k in range(0, len(R), 128)]) for R in (A, E)]
Z = {n: raw(n) for n in ("final2", "tw_1_k0", "tw_1_k25", "hi_1", "hd_1")}; T = {}
for c in (("final2",), ("tw_1_k25",), ("tw_1_k0",), ("hi_1",), ("hd_1",), ("tw_1_k25", "hd_1"), ("tw_1_k0", "hd_1"), ("hi_1", "hd_1"), ("tw_1_k25", "hi_1")):
    P = []
    for w in (0, 1):
        z = Z[c[0]][1][w].copy(); z[:, 3:5] = np.mean([Z[n][1][w][:, 3:5] for n in c], 0); P.append([together(q[None], Z[c[0]][0]) for q in z])
    p, e = P; r = S.right; T["+".join(c)] = t = dict(models=len(c), covered=r(p, [t[:3] for t in la if t[3]]), covered_driver=r(p, [t[:3] for t in la if t[3] and t[1] == "driver"]), bare=r(p, [t[:3] for t in la if t[2] == "N" and not t[3]]), helmets=r(p, [t[:3] for t in la if t[2] == "H"]), earlier=round((r(e, [t for t in le if t[2] == "N"]) + r(e, [t for t in le if t[2] == "H"])) / 2, 1)); print("+".join(c), t, flush=True)
o = T["final2"]; ok = {k: t for k, t in T.items() if k != "final2" and t["helmets"] >= o["helmets"] - 1 and t["earlier"] >= o["earlier"] - 1}; top = max(t["covered"] for t in ok.values()) if ok else 0
best = min((k for k, t in ok.items() if t["covered"] >= top - .5), key=lambda k: (ok[k]["models"], -ok[k]["covered"])) if ok else None
json.dump(dict(table=T, best=best, heads=dict(covered=sum(t[3] for t in la), helmets=sum(t[2] == "H" for t in la))), open("local/pass/caps_choice11.json", "w"), indent=1); print("best:", best)
