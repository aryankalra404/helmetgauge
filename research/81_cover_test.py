"""Round 9 (docs/TEST-PLAN.md): people in caps, scarves and turbans, and ordinary riders, on fresh pictures.
usage: 81_cover_test.py pick       -> local/capr/tc_N.jpg (put forward by SigLIP 2, best first) and tr_N.jpg (drawn at random), for reading by eye with no model answers
       81_cover_test.py lock       -> reads local/capr/tc.txt and tr.txt, writes data/test9_labels.json
       81_cover_test.py final OLD NEW   -> both models answer once; refuses to run twice"""
import importlib, json, os, re, sys
import numpy as np
from PIL import Image
S78 = importlib.import_module("78_find_covers"); D = "local/capr/"; OUT = "data/test9_results.json"
def pool():
    """Bengaluru photos nobody used, and the last 35% of the dry Jodhpur drive. In Jodhpur a rider stays in view for a while: one two-wheeler per 6 seconds and size of picture is kept by hand when read."""
    out = []
    for f, z in (("val.json", "val.npz"), ("jodhpur_1112.json", "jodhpur_1112.npz")):
        if not os.path.exists(D + z): continue
        R = [r for r in json.load(open(D + f)) if r["h"] >= 140]; s = np.load(D + z)["score"]; assert len(s) == len(R); out.append((R, s))
    return out
if __name__ == "__main__":
    if sys.argv[1] == "more":  # a second random draw, nobody twice, made before any model answered
        R, _ = pool()[0]; seen = set(json.load(open(D + "trb.json"))); g = np.random.default_rng(10); rest = [r for r in R if r["who"] not in seen]; S78.sheet([rest[i] for i in g.choice(len(rest), 360, replace=False)], D, "trc")
    if sys.argv[1] == "pick":
        n, g = [int(v) for v in sys.argv[2:4]], np.random.default_rng(9)
        for (R, s), name in zip(pool(), ("b", "j")):
            I = np.argsort(-s)[:n[0]]; S78.sheet([R[i] for i in I], D, "tc" + name); S78.sheet([R[i] for i in g.choice(len(R), min(n[1], len(R)), replace=False)], D, "tr" + name)
