"""Run the app on night, rain and village-road clips and score it against labels read by eye. The app follows riders for 3 seconds around the labelled moment.
usage: 66_run_weather.py practice   (clips set aside for training, labels in data/weather_practice.json)
       66_run_weather.py final      (the test, data/test7_labels.json; refuses to run twice)
       66_run_weather.py stills     (round 7b, data/test7b_labels.json, each picture on its own as in `count` with photos; refuses to run twice)
       66_run_weather.py stills-practice   (the same on the practice clips, to try the script)"""
import json, os, sys
from collections import defaultdict
import cv2, numpy as np
from PIL import Image
from helmetgauge.riders import together
from helmetgauge.track import RATE, best_looks, facts, follow, passing, real
from helmetgauge.vision import Analyser, NO_HELMET_LINE, _iou
AROUND, HIGH, OUT = 1.5, 140, "local/extra/result.json"; FILES = {s["id"]: s["file"] for s in json.load(open("local/extra/sources.json"))["sources"]}
def part(clip, t):
    v = cv2.VideoCapture("local/extra/" + FILES[clip]); fps = v.get(5) or 25; a = max(0, int((t - AROUND) * fps)); v.set(cv2.CAP_PROP_POS_FRAMES, a); mid, out = int(t * fps), []; step = fps / RATE; want = {round(mid + k * step) for k in range(-20, 21)}
    for i in range(a, mid + int(AROUND * fps) + 1):
        if not v.grab(): break
        if i in want: out.append(((i - mid) / fps, Image.fromarray(v.retrieve()[1][..., ::-1])))
    return out
def watch(eye, clip, t):
    out = []
    for k in follow(iter(part(clip, t)), eye.find):
        if not real(k): continue
        Q = best_looks(k); p = together(eye.riders([(q.im, q.vehicle.box) for q in Q]), eye.riders.fit); p["ridden"] = passing(p["ridden"], facts(k)); i = int(np.argmin(np.abs(np.array(k.times))))
        if abs(k.times[i]) < .3: out.append(dict(box=[float(q) for q in k.boxes[i]], p={a: float(b) for a, b in p.items()}))
    return out
def numbers(rows):
    n = found = 0; hit = {"H": [0, 0], "N": [0, 0]}; says = []
    for r, p in rows:
        n += 1; ok = p is not None and p["ridden"] >= .5; found += ok
        for role, l in zip(("driver", "behind"), r["label"]):
            if l == "?" or not ok: continue
            no = p["no_" + role]; hit[l][1] += 1; hit[l][0] += (no > NO_HELMET_LINE) == (l == "N"); says.append((l == "N", no))
    b, h = (100 * hit[l][0] / hit[l][1] if hit[l][1] else np.nan for l in "NH"); s = np.array(says, float).reshape(-1, 2).mean(0) if says else [np.nan] * 2
    return dict(two_wheelers=n, found=100 * found / max(n, 1), people=len(says), bare_heads=hit["N"][1], bare=b, helmets=h, average=(b + h) / 2, eye=100 - 100 * s[0], computer=100 - 100 * s[1], off=100 * (s[0] - s[1]))
def score(R, T):
    at = defaultdict(list)
    for r in R:
        if r["label"].strip("?") in ("", "x"): continue
        m, i = max(((_iou(r["box"], k["box"]), i) for i, k in enumerate(T[f"{r['clip']}|{r['t']}"])), default=(0, -1)); at[r["clip"]].append((r, T[f"{r['clip']}|{r['t']}"][i]["p"] if m > .4 else None))
    out = {}
    for name, keep in [("all", lambda r: r["box"][3] >= HIGH)] + [(k, lambda r, k=k: k in r["kind"] and r["box"][3] >= HIGH) for k in ("night", "rain", "rural")] + [("smaller, 110 to 140 pixels", lambda r: r["box"][3] < HIGH)]:
        C = {c: q for c, v in at.items() if (q := [x for x in v if keep(x[0])])}; a = numbers([x for q in C.values() for x in q]); g = np.random.default_rng(1); K = list(C); B = [numbers([x for c in g.choice(K, len(K)) for x in C[c]]) for _ in range(1000)]
        out[name] = {k: round(float(v), 1) for k, v in a.items()} | dict(clips=len(C), range={k: [round(float(q), 1) for q in np.nanpercentile([b[k] for b in B], (2.5, 97.5))] for k in ("found", "bare", "helmets", "average", "off")})
    return out
if __name__ == "__main__":
    if sys.argv[1].startswith("stills"):
        final = sys.argv[1] == "stills"; OUT = OUT.replace("result", "result_7b")
        if final and os.path.exists(OUT): sys.exit("This test has been run already.")
        R = json.load(open("data/test7b_labels.json" if final else "data/weather_practice.json")); at = f"local/extra/{'test2' if final else 'train'}_frames/"; eye = Analyser()
        T = {f"{c}|{t}": [dict(box=[float(q) for q in v.box], p={a: float(b) for a, b in v.says.items()}) for v in eye(Image.open(f"{at}{c}_{t:.2f}.jpg").convert("RGB"))] for c, t in sorted({(r["clip"], r["t"]) for r in R})}; S = score(R, T)
        if final: json.dump(dict(score=S, pictures=T), open(OUT, "w"))
        for k, q in S.items(): print(k, json.dumps(q))
        sys.exit()
    final = sys.argv[1] == "final"
    if final and os.path.exists(OUT): sys.exit("This test has been run already.")
    R = json.load(open("data/test7_labels.json" if final else "data/weather_practice.json")); eye = Analyser(); T = {f"{c}|{t}": watch(eye, c, t) for c, t in sorted({(r["clip"], r["t"]) for r in R})}; S = score(R, T)
    if final: json.dump(dict(score=S, tracks=T), open(OUT, "w"))
    for k, q in S.items(): print(k, json.dumps(q))
