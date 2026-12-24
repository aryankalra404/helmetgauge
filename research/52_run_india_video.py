"""Run the app on the Indian video clips and score it once against the labels by eye.
usage: 52_run_india_video.py try      (only the two clips that are not in the test, to see that this script works)
       52_run_india_video.py final    (the test; refuses to run twice)"""
import json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image
from helmetgauge.riders import count_of, together
from helmetgauge.track import RATE, best_looks, facts, follow, passing, real
from helmetgauge.vision import Analyser, NO_HELMET_LINE, _iou
D, FPS, OUT = "local/india_video/TrafficCAM_full/", 12.5, "local/india_video/result.json"  # about 12 to 15 pictures a second by the clock in the picture

def moments(folder):
    at = lambda f: int(f[5:-4].strip("_"))  # one picture of the set is called frame10_.jpg
    F, nxt = sorted((f for f in os.listdir(folder) if f.endswith(".jpg")), key=at), 0.0
    for f in F:
        t = at(f) / 2 / FPS
        if t + 1e-6 >= nxt: yield t, Image.open(f"{folder}/{f}").convert("RGB"); nxt += 1 / RATE

def watch(eye, folder):
    out = []
    for k in follow(moments(folder), eye.find):
        if not real(k): continue
        Q = best_looks(k); p = together(eye.riders([(q.im, q.vehicle.box) for q in Q]), eye.riders.fit); p["ridden"] = passing(p["ridden"], facts(k))
        out.append(dict(start=k.times[0], box=[float(v) for v in k.boxes[0]], p={a: float(b) for a, b in p.items()}))
    return out

def score(R, T):
    """R: labelled two-wheelers. T: clip -> followed two-wheelers. Each labelled one gets the track that starts on top of it."""
    rows = []
    for r in R:
        near = [(_iou(r["box"], k["box"]), i) for i, k in enumerate(T[r["clip"]]) if k["start"] < .35]; m, i = max(near, default=(0, -1))
        rows.append((r, T[r["clip"]][i]["p"] if m > .4 else None))
    clips = sorted({r["clip"] for r in R}); at = defaultdict(list)
    for q in rows: at[q[0]["clip"]].append(q)
    def numbers(C):
        n = found = 0; hit = {"H": [0, 0], "N": [0, 0]}; true, says = np.zeros(2), np.zeros(2)
        for r, p in (q for c in C for q in at[c]):
            if r["label"].strip("?") == "": continue
            n += 1; ok = p is not None and p["ridden"] >= .5; found += ok
            for role, l in zip(("driver", "behind"), r["label"]):
                if l == "?" or not ok: continue
                no = p["no_" + role]; hit[l][1] += 1; hit[l][0] += (no > NO_HELMET_LINE) == (l == "N"); true += (1, l == "N"); says += (1, no)
        b, h = (100 * hit[l][0] / max(hit[l][1], 1) for l in "NH")
        return dict(two_wheelers=n, found=100 * found / max(n, 1), bare=b, helmets=h, average=(b + h) / 2, people=int(true[0]), eye=100 - 100 * true[1] / max(true[0], 1), computer=100 - 100 * says[1] / max(says[0], 1))
    a = numbers(clips); a["off"] = a["computer"] - a["eye"]; g = np.random.default_rng(1)
    B = [numbers(g.choice(clips, len(clips))) for _ in range(1000)]
    rng = {k: [round(float(v), 1) for v in np.percentile([(b["computer"] - b["eye"]) if k == "off" else b[k] for b in B], (2.5, 97.5))] for k in ("found", "bare", "helmets", "average", "off")}
    cams = {c: numbers([k for k in clips if at[k][0][0]["camera"] == c]) for c in sorted({r["camera"] for r in R})}
    return dict(all={k: round(v, 1) for k, v in a.items()}, range=rng, cameras={c: {k: round(v, 1) for k, v in q.items()} for c, q in cams.items()})

if __name__ == "__main__":
    where = lambda c: next(f"{D}{p}/{c}" for p in ("FirstFrame_annotate-1", "Fully_annotate") if os.path.exists(f"{D}{p}/{c}/frame0.json"))
    if sys.argv[1] == "try":
        R = []
        for c in ("Noida_1650520218.8214695", "ND_O3_1657255031.5557027"):
            for s in json.load(open(where(c) + "/frame0.json"))["shapes"]:
                x, y = [p[0] for p in s["points"]], [p[1] for p in s["points"]]
                if s["label"] == "MotorBike" and max(y) - min(y) > 120: R.append(dict(clip=c, camera=c[:5], box=[min(x), min(y), max(x) - min(x), max(y) - min(y)], label="H"))
    else:
        if os.path.exists(OUT): sys.exit("This test has been run already.")
        R = [r for r in json.load(open("data/test6_labels.json")) if r["label"] != "x"]
    eye = Analyser(); T = {c: watch(eye, where(c)) for c in sorted({r["clip"] for r in R})}; S = score(R, T)
    if sys.argv[1] == "final": json.dump(dict(score=S, tracks=T), open(OUT, "w"))
    print(json.dumps(S["all"]), "\nranges", S["range"]); [print(c, q) for c, q in S["cameras"].items()]
