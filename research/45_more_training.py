"""The clips and photos of rounds 3 to 5 are used up, so they may now teach the model. Cuts pictures of each two-wheeler, as 26 does.
usage: 45_more_training.py   -> local/crops/myanmar2, local/crops/india2 and their .json files"""
import importlib, json, os, pickle
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from helmetgauge.vision import _iou
M26 = importlib.import_module("26_make_crops"); T23, C, OUT = M26.T23, M26.C, M26.OUT

def clip(a):
    folder, name = a; L = T23.labels(name); K = [type("K", (), r) for r in pickle.load(open(f"{C.D}{folder}/{name}.pkl", "rb"))]; M, ids = T23.pair(K, L)
    say = {g: M26.letters(Counter(l for _, l in d.values()).most_common(1)[0][0]) for g, d in L.items()}; used, want = Counter(), {}
    for n, (k, m) in enumerate(zip(K, M)):
        if m.size and m.max() >= 3:
            g = ids[int(m.argmax())]; ok = [(round(t * 10), b) for t, b in zip(k.times, k.boxes) if b[3] >= 110 and round(t * 10) in L[g] and _iou(b, L[g][round(t * 10)][0]) > .5]
            for i in sorted({int(i) for i in np.linspace(0, len(ok) - 1, min(4, len(ok)))}) if ok else []:
                if used[g] < 4: want.setdefault(ok[i][0], []).append((ok[i][1], say[g], g)); used[g] += 1
        elif len(k.times) >= 25 and k.moved < .3 and max(b[3] for b in k.boxes) >= 110:
            for i in (0, len(k.times) - 1): want.setdefault(round(k.times[i] * 10), []).append((k.boxes[i], "-", f"parked{n}"))
    out, F = [], sorted(os.listdir(f"{C.D}clips/{name}"))
    for f, Q in want.items():
        im = Image.open(f"{C.D}clips/{name}/{F[f]}").convert("RGB")
        for n, (b, l, g) in enumerate(Q): c, box = M26.cut(im, b); p = f"{name}_{f}_{n}.jpg"; c.save(OUT + "myanmar2/" + p, quality=90); out.append(dict(file=p, group=name, who=f"{name}/{g}", box=box, label=l, h=round(b[3])))
    return out

def photo(a):
    f, Q = a; im = Image.open(next(d + f for d in M26.IMG if os.path.exists(d + f))).convert("RGB"); out = []
    for r, part in Q: c, box = M26.cut(im, r["box"]); q = f"{f[:-4]}_{r['i']}.jpg"; c.save(OUT + "india2/" + q, quality=90); out.append(dict(file=q, group=f, who=f"{f}/{r['i']}", box=box, label=r["label"], part=part, h=round(r["box"][3])))
    return out

if __name__ == "__main__":
    J = [(d, f[:-4]) for d in ("test_final", "test_rise") for f in sorted(os.listdir(C.D + d)) if f.endswith(".pkl")]; by = {}
    for k in (4, 5):
        for r in json.load(open(f"data/test{k}_labels.json")): by.setdefault(r["frame"], []).append((r, f"round{ {4: 3, 5: 5}[k]}"))
    for name, fn, jobs in (("myanmar2", clip, J), ("india2", photo, list(by.items()))):
        os.makedirs(OUT + name, exist_ok=True)
        with ProcessPoolExecutor(6) as p: out = [r for R in p.map(fn, jobs, chunksize=4) for r in R]
        json.dump(out, open(f"{OUT}{name}.json", "w")); print(name, len(out), "pictures of", len({r["who"] for r in out}), "two-wheelers", Counter(r["label"] for r in out).most_common(8), Counter(r.get("part") or r["group"].rsplit("_", 1)[0] for r in out))
